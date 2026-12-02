from __future__ import annotations

import hashlib
import hmac
import json
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from urllib.parse import parse_qsl

from sqlalchemy import and_, select, update
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.application.audit_service import AuditService
from app.application.public_quote_service import PublicQuoteService
from app.application.quote_service import QuoteService
from app.application.sharing_service import SharingService
from app.application.tenant_context import TenantContext
from app.application.tenant_service import TenantService
from app.domain.errors import ConflictError, ForbiddenError, NotFoundError, TelegramDisabled, TelegramNotLinked, UnauthorizedError
from app.domain.money import Money
from app.domain.ports import TelegramPort
from app.domain.token import TokenService
from app.infrastructure.db import models
from app.infrastructure.db.repositories import AuditRepository
from app.infrastructure.db.session import utc_now
from app.settings import Settings

COMMANDS = [
    {"command": "start", "description": "Iniciar o vincular"},
    {"command": "menu", "description": "Ver opciones disponibles"},
    {"command": "crear_negocio", "description": "Registrar un negocio"},
    {"command": "mis_cotizaciones", "description": "Ver mis cotizaciones"},
    {"command": "nueva", "description": "Crear cotización"},
    {"command": "ayuda", "description": "Ayuda"},
    {"command": "configurar", "description": "Configurar negocio"},
    {"command": "vincular", "description": "Vincular usuario interno"},
]


class TelegramService:
    def __init__(self, db: Session, settings: Settings, port: TelegramPort) -> None:
        self.db = db
        self.settings = settings
        self.port = port

    def _ensure_enabled(self) -> None:
        if not self.settings.telegram_enabled:
            raise TelegramDisabled("Telegram no está habilitado")

    def _mini_app_markup(self, text: str, path: str = "") -> dict | None:
        base_url = self.settings.telegram_mini_app_url
        if not base_url:
            return None
        url = base_url.rstrip("/")
        if path:
            url = f"{url}/{path.lstrip('/')}"
        return {"inline_keyboard": [[{"text": text, "web_app": {"url": url}}]]}

    def register_commands(self) -> None:
        self._ensure_enabled()
        self.port.set_my_commands(COMMANDS)
        if self.settings.telegram_mini_app_url:
            self.port.set_chat_menu_button({
                "type": "web_app",
                "text": "Abrir app",
                "web_app": {"url": self.settings.telegram_mini_app_url},
            })

    def _menu_markup(self, role: str) -> dict:
        rows = [["❓ Ayuda"]]
        if role == "SELLER":
            rows.insert(0, ["📄 Ver cotizaciones", "➕ Crear cotización"])
        if role == "BUSINESS_ADMIN":
            rows.insert(0, ["📄 Ver cotizaciones"])
            rows.extend(
                [
                    ["👥 Usuarios", "⚙ Configuración"],
                    ["👤 Clientes"],
                    ["📊 Reportes", "📚 Catálogo"],
                ]
            )
        elif role == "SELLER":
            rows.append(["👤 Clientes"])
        app_button = {"text": "📱 Abrir Mini App"}
        if self.settings.telegram_mini_app_url:
            app_button["web_app"] = {"url": self.settings.telegram_mini_app_url}
        rows.append([app_button])
        return {
            "keyboard": rows,
            "resize_keyboard": True,
            "is_persistent": True,
            "input_field_placeholder": "Escribe lo que necesitas…",
        }

    def _customer_menu_markup(self) -> dict:
        return {
            "keyboard": [["❓ Ayuda"]],
            "resize_keyboard": True,
            "is_persistent": True,
            "input_field_placeholder": "Elige una opción…",
        }

    def _send_internal_menu(self, chat_id: str, context: TenantContext, text: str) -> None:
        if context.must_change_password:
            self.port.send_message(
                chat_id,
                "Debes cambiar tu contraseña temporal en la Mini App antes de usar el bot.",
                self._mini_app_markup("Cambiar contraseña", "cambiar-clave"),
            )
            return
        self.port.send_message(chat_id, text, self._menu_markup(context.role))

    def _normalize_intent_text(self, text: str) -> str:
        normalized = unicodedata.normalize("NFD", text.lower().strip().lstrip("/"))
        normalized = "".join(char for char in normalized if unicodedata.category(char) != "Mn")
        return re.sub(r"[^a-z0-9]+", " ", normalized).strip()

    def _intent(self, text: str) -> str | None:
        normalized = self._normalize_intent_text(text)
        if normalized.startswith(("no ", "nunca ")):
            return None
        if normalized in {"menu", "inicio", "ayuda", "help", "start"}:
            return "menu" if normalized in {"menu", "inicio", "start"} else "help"
        if normalized in {"mis cotizaciones", "ver cotizaciones"}:
            return "quotes"
        if normalized in {
            "crear negocio",
            "crear mi negocio",
            "registrar negocio",
            "registrar mi negocio",
            "nuevo negocio",
            "nueva empresa",
            "crear empresa",
        }:
            return "create_business"
        if normalized in {"nueva", "crear cotizacion", "nueva cotizacion"}:
            return "new_quote"
        words = set(normalized.split())
        quote_action = {"crear", "nueva", "hacer", "generar", "elaborar", "registrar"}
        view_action = {"ver", "mostrar", "listar", "consultar", "revisar"}
        if "cotizacion" in words or "cotizaciones" in words:
            if words & quote_action:
                return "new_quote"
            if words & view_action or words & {"mis", "estado", "estados"}:
                return "quotes"
        if "cotizar" in words:
            return "new_quote"
        if normalized in {"usuarios", "gestionar usuarios", "ver usuarios"}:
            return "users"
        if words & {"usuario", "usuarios", "empleado", "empleados"} and words & {
            "crear", "nuevo", "nueva", "registrar", "agregar", "anadir", "alta",
            "invitar", "gestionar", "gestion", "ver", "listar", "revisar",
        }:
            return "users"
        if "cliente" in words or "clientes" in words:
            return "customers"
        if words & {"configurar", "configuracion", "negocio"}:
            return "settings"
        if words & {"reporte", "reportes"}:
            return "reports"
        if words & {"catalogo", "productos", "producto"}:
            return "catalog"
        if "app" in words or "aplicacion" in words:
            return "app"
        return None

    def _open_app(self, chat_id: str, context: TenantContext, label: str, path: str) -> None:
        if not self.settings.telegram_mini_app_url:
            self._send_internal_menu(
                chat_id,
                context,
                "La Mini App no está configurada. Puedes usar las opciones disponibles en este bot.",
            )
            return
        self.port.send_message(
            chat_id,
            f"Continúa en la Mini App: {label}.",
            self._mini_app_markup(label, path),
        )

    def _pending_quote_flow(self, chat_id: str):
        return self.db.execute(
            select(models.telegram_pending_inputs).where(
                models.telegram_pending_inputs.c.chat_id == str(chat_id),
                models.telegram_pending_inputs.c.flow == "QUOTE_CREATE",
                models.telegram_pending_inputs.c.expires_at > utc_now(),
            )
        ).mappings().first()

    def _save_quote_flow(self, chat_id: str, step: str, payload: dict) -> None:
        now = datetime.now(timezone.utc)
        expires = (now + timedelta(minutes=20)).isoformat().replace("+00:00", "Z")
        existing = self.db.execute(
            select(models.telegram_pending_inputs.c.chat_id).where(
                models.telegram_pending_inputs.c.chat_id == str(chat_id)
            )
        ).scalar_one_or_none()
        values = {
            "delivery_id": None,
            "action": "CREATE_QUOTE",
            "flow": "QUOTE_CREATE",
            "step": step,
            "payload_json": json.dumps(payload, ensure_ascii=False),
            "expires_at": expires,
        }
        if existing:
            self.db.execute(
                update(models.telegram_pending_inputs)
                .where(models.telegram_pending_inputs.c.chat_id == str(chat_id))
                .values(**values)
            )
        else:
            self.db.execute(
                models.telegram_pending_inputs.insert().values(chat_id=str(chat_id), **values)
            )
        self.db.commit()

    def _clear_quote_flow(self, chat_id: str) -> None:
        self.db.execute(
            models.telegram_pending_inputs.delete().where(
                models.telegram_pending_inputs.c.chat_id == str(chat_id),
                models.telegram_pending_inputs.c.flow == "QUOTE_CREATE",
            )
        )
        self.db.commit()

    def _start_quote_flow(self, chat_id: str, context: TenantContext) -> dict:
        if context.role != "SELLER":
            self._send_internal_menu(chat_id, context, "Solo los vendedores pueden crear cotizaciones.")
            return {"ok": True}
        customers = self.db.execute(
            select(models.customers.c.id, models.customers.c.nombre)
            .where(
                models.customers.c.tenant_id == context.tenant_id,
                models.customers.c.deleted_at.is_(None),
            )
            .order_by(models.customers.c.nombre)
            .limit(10)
        ).mappings().all()
        if not customers:
            self._send_internal_menu(chat_id, context, "Primero registra un cliente en la Mini App.")
            self._open_app(chat_id, context, "Clientes", "clientes")
            return {"ok": True}
        payload = {"customers": [dict(row) for row in customers], "items": []}
        self._save_quote_flow(chat_id, "CUSTOMER", payload)
        markup = {
            "inline_keyboard": [
                [{"text": row["nombre"][:60], "callback_data": f"q:c:{row['id']}"}]
                for row in customers
            ]
        }
        self.port.send_message(
            chat_id,
            "Vamos a crear un borrador de cotización. Elige el cliente:",
            markup,
        )
        return {"ok": True}

    def _show_quote_items(self, chat_id: str, context: TenantContext, payload: dict) -> dict:
        catalog = self.db.execute(
            select(models.catalog_items.c.id, models.catalog_items.c.name)
            .where(
                models.catalog_items.c.tenant_id == context.tenant_id,
                models.catalog_items.c.active == 1,
                models.catalog_items.c.deleted_at.is_(None),
            )
            .order_by(models.catalog_items.c.name)
            .limit(10)
        ).mappings().all()
        if not catalog:
            self._clear_quote_flow(chat_id)
            self._send_internal_menu(chat_id, context, "No hay productos activos en el catálogo.")
            return {"ok": True}
        payload["catalog"] = [dict(row) for row in catalog]
        self._save_quote_flow(chat_id, "ITEM", payload)
        markup = {
            "inline_keyboard": [
                [{"text": row["name"][:60], "callback_data": f"q:i:{row['id']}"}]
                for row in catalog
            ]
        }
        self.port.send_message(chat_id, "Elige un producto o servicio:", markup)
        return {"ok": True}

    def _handle_quote_callback(self, callback: dict, chat_id: str, context: TenantContext | None) -> dict:
        callback_id = callback.get("id")
        if not context or context.role != "SELLER" or context.must_change_password:
            self._answer(callback_id, "Acción no permitida")
            return {"ok": True}
        pending = self._pending_quote_flow(chat_id)
        if not pending:
            self._answer(callback_id, "La sesión del formulario venció")
            self.port.send_message(chat_id, "Inicia de nuevo desde el menú.")
            return {"ok": True}
        payload = json.loads(pending["payload_json"] or "{}")
        parts = str(callback.get("data", "")).split(":")
        action = parts[1] if len(parts) > 1 else ""
        if action == "cancel":
            self._clear_quote_flow(chat_id)
            self._send_internal_menu(chat_id, context, "Creación de cotización cancelada.")
            self._answer(callback_id, "Cancelado")
            return {"ok": True}
        if action == "c" and len(parts) == 3 and pending["step"] == "CUSTOMER":
            selected = next((row for row in payload.get("customers", []) if row["id"] == parts[2]), None)
            if not selected:
                self._answer(callback_id, "Cliente no válido")
                return {"ok": True}
            payload.update({"customer_id": selected["id"], "customer_name": selected["nombre"]})
            self._answer(callback_id)
            return self._show_quote_items(chat_id, context, payload)
        if action == "i" and len(parts) == 3 and pending["step"] == "ITEM":
            selected = next((row for row in payload.get("catalog", []) if row["id"] == parts[2]), None)
            if not selected:
                self._answer(callback_id, "Producto no válido")
                return {"ok": True}
            payload["selected_item"] = selected
            self._save_quote_flow(chat_id, "QUANTITY", payload)
            self.port.send_message(
                chat_id,
                f"¿Cuántas unidades de {selected['name']} necesitas? Envía un número entero entre 1 y 10000.",
                {"force_reply": True},
            )
            self._answer(callback_id)
            return {"ok": True}
        if action == "add" and pending["step"] == "CONFIRM":
            self._answer(callback_id)
            return self._show_quote_items(chat_id, context, payload)
        if action == "confirm" and pending["step"] == "CONFIRM" and payload.get("items"):
            return self._finish_quote_flow(chat_id, context, payload, callback_id)
        self._answer(callback_id, "Acción no válida")
        return {"ok": True}

    def _handle_quote_quantity(self, chat_id: str, context: TenantContext, text: str) -> dict:
        if text.strip().lower() in {"cancelar", "cancel", "/cancelar"}:
            self._clear_quote_flow(chat_id)
            self._send_internal_menu(chat_id, context, "Creación de cotización cancelada.")
            return {"ok": True}
        pending = self._pending_quote_flow(chat_id)
        if not pending:
            return {"ok": True}
        if not re.fullmatch(r"\d{1,5}", text.strip()) or not 1 <= int(text.strip()) <= 10000:
            self.port.send_message(chat_id, "Envía un número entero entre 1 y 10000, o escribe «cancelar».")
            return {"ok": True}
        payload = json.loads(pending["payload_json"] or "{}")
        item = payload.get("selected_item")
        if not item:
            self._clear_quote_flow(chat_id)
            self._send_internal_menu(chat_id, context, "El formulario venció. Intenta de nuevo.")
            return {"ok": True}
        payload.setdefault("items", []).append(
            {"catalog_item_id": item["id"], "name": item["name"], "quantity": int(text.strip())}
        )
        payload.pop("selected_item", None)
        self._save_quote_flow(chat_id, "CONFIRM", payload)
        lines = [f"• {row['name']} × {row['quantity']}" for row in payload["items"]]
        markup = {
            "inline_keyboard": [
                [
                    {"text": "Agregar producto", "callback_data": "q:add"},
                    {"text": "Crear borrador", "callback_data": "q:confirm"},
                ],
                [{"text": "Cancelar", "callback_data": "q:cancel"}],
            ]
        }
        self.port.send_message(
            chat_id,
            f"Cliente: {payload['customer_name']}\n" + "\n".join(lines) + "\n¿Deseas agregar otro producto o crear el borrador?",
            markup,
        )
        return {"ok": True}

    def _finish_quote_flow(
        self,
        chat_id: str,
        context: TenantContext,
        payload: dict,
        callback_id: str | None,
    ) -> dict:
        customer = self.db.execute(
            select(models.customers.c.id).where(
                models.customers.c.id == payload.get("customer_id"),
                models.customers.c.tenant_id == context.tenant_id,
                models.customers.c.deleted_at.is_(None),
            )
        ).scalar_one_or_none()
        catalog_rows = self.db.execute(
            select(models.catalog_items)
            .where(
                models.catalog_items.c.tenant_id == context.tenant_id,
                models.catalog_items.c.active == 1,
                models.catalog_items.c.deleted_at.is_(None),
                models.catalog_items.c.id.in_(
                    [row["catalog_item_id"] for row in payload.get("items", [])]
                ),
            )
        ).mappings().all()
        catalog_by_id = {row["id"]: row for row in catalog_rows}
        if not customer or any(row["catalog_item_id"] not in catalog_by_id for row in payload["items"]):
            self._clear_quote_flow(chat_id)
            self._answer(callback_id, "Los datos cambiaron")
            self._send_internal_menu(chat_id, context, "El cliente o un producto ya no está disponible. Inicia de nuevo.")
            return {"ok": True}
        currency = self.db.execute(
            select(models.tenant_settings.c.currency).where(
                models.tenant_settings.c.tenant_id == context.tenant_id
            )
        ).scalar_one()
        lines = []
        for selected in payload["items"]:
            item = catalog_by_id[selected["catalog_item_id"]]
            lines.append(
                SimpleNamespace(
                    catalog_item_id=item["id"],
                    description=item["name"],
                    unit=item["unit"],
                    quantity=selected["quantity"],
                    unit_price=SimpleNamespace(
                        amount=Money.from_cents(int(item["unit_price_cents"])).to_string(),
                        currency=currency,
                    ),
                    line_discount=None,
                    tax_rate=None,
                )
            )
        quote = QuoteService(self.db, self.settings).create(
            context,
            SimpleNamespace(
                customer_id=payload["customer_id"],
                seller_id=context.user_id,
                lines=lines,
                additional_charges=[],
                global_discount=None,
                conditions="",
                notes="",
                valid_until=None,
            ),
        )
        self._clear_quote_flow(chat_id)
        total = quote["totals"]["total"]
        self.port.send_message(
            chat_id,
            f"Borrador creado para {payload['customer_name']}. Total: {total['amount']} {total['currency']}.",
            self._mini_app_markup("Abrir cotización", f"cotizaciones/{quote['id']}"),
        )
        self._answer(callback_id, "Borrador creado")
        return {"ok": True}

    def link_internal_user(self, context: TenantContext, init_data: str) -> dict:
        self._ensure_enabled()
        if context.role == "PLATFORM_ADMIN" or not context.tenant_id:
            raise ForbiddenError("Solo usuarios de un negocio pueden vincular Telegram")

        telegram_user = self._verified_init_data_user(init_data)
        chat_id = str(telegram_user["id"])
        existing_chat = self.db.execute(
            select(models.telegram_user_links).where(models.telegram_user_links.c.chat_id == chat_id)
        ).mappings().first()
        if existing_chat and (
            existing_chat["tenant_id"] != context.tenant_id
            or existing_chat["user_id"] != context.user_id
        ):
            raise ConflictError("Esta cuenta de Telegram ya está vinculada a otro usuario")

        existing_user = self.db.execute(
            select(models.telegram_user_links).where(
                models.telegram_user_links.c.tenant_id == context.tenant_id,
                models.telegram_user_links.c.user_id == context.user_id,
            )
        ).mappings().first()
        if (
            existing_user
            and existing_user["chat_id"] == chat_id
            and existing_user["status"] == "LINKED"
        ):
            return {"linked": True}
        now = utc_now()
        values = {
            "chat_id": chat_id,
            "telegram_username": telegram_user.get("username"),
            "status": "LINKED",
            "linked_at": now,
            "blocked_at": None,
            "updated_at": now,
        }
        if existing_user:
            self.db.execute(
                update(models.telegram_user_links)
                .where(
                    models.telegram_user_links.c.tenant_id == context.tenant_id,
                    models.telegram_user_links.c.user_id == context.user_id,
                )
                .values(**values)
            )
        else:
            self.db.execute(
                models.telegram_user_links.insert().values(
                    tenant_id=context.tenant_id,
                    user_id=context.user_id,
                    created_at=now,
                    **values,
                )
            )
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context,
            "TELEGRAM_USER_LINKED",
            "user",
            context.user_id,
            after={"telegram_username": telegram_user.get("username")},
        )
        self.db.commit()
        return {"linked": True}

    def _customer(self, tenant_id: str, customer_id: str):
        row = self.db.execute(
            select(models.customers).where(
                models.customers.c.tenant_id == tenant_id,
                models.customers.c.id == customer_id,
                models.customers.c.deleted_at.is_(None),
            )
        ).mappings().first()
        if not row:
            raise NotFoundError("Cliente no encontrado")
        return row

    def _internal_link(self, chat_id: str):
        return self.db.execute(
            select(models.telegram_user_links).where(models.telegram_user_links.c.chat_id == str(chat_id), models.telegram_user_links.c.status == "LINKED")
        ).mappings().first()

    def _customer_link(self, chat_id: str):
        return self.db.execute(
            select(models.telegram_customer_links).where(models.telegram_customer_links.c.chat_id == str(chat_id), models.telegram_customer_links.c.status == "LINKED")
        ).mappings().first()

    def _telegram_identity_has_link(self, chat_id: str) -> bool:
        user_link = self.db.execute(
            select(models.telegram_user_links.c.user_id).where(
                models.telegram_user_links.c.chat_id == str(chat_id)
            )
        ).first()
        customer_link = self.db.execute(
            select(models.telegram_customer_links.c.customer_id).where(
                models.telegram_customer_links.c.chat_id == str(chat_id)
            )
        ).first()
        return user_link is not None or customer_link is not None

    @staticmethod
    def _is_private_chat(message: dict, chat_id: str) -> bool:
        chat = message.get("chat") or {}
        sender = message.get("from") or {}
        return chat.get("type") == "private" and str(sender.get("id") or "") == chat_id

    def _business_registration_pending(self, chat_id: str):
        return self.db.execute(
            select(models.telegram_pending_inputs).where(
                models.telegram_pending_inputs.c.chat_id == str(chat_id),
                models.telegram_pending_inputs.c.flow == "BUSINESS_REGISTRATION",
                models.telegram_pending_inputs.c.expires_at > utc_now(),
            )
        ).mappings().first()

    def _save_business_registration(self, chat_id: str, step: str, payload: dict) -> None:
        expires = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat().replace("+00:00", "Z")
        self.db.execute(
            models.telegram_pending_inputs.delete().where(
                models.telegram_pending_inputs.c.chat_id == str(chat_id),
                models.telegram_pending_inputs.c.expires_at <= utc_now(),
            )
        )
        existing = self.db.execute(
            select(models.telegram_pending_inputs.c.chat_id).where(
                models.telegram_pending_inputs.c.chat_id == str(chat_id)
            )
        ).scalar_one_or_none()
        values = {
            "flow": "BUSINESS_REGISTRATION",
            "step": step,
            "action": "CREATE_TENANT",
            "delivery_id": None,
            "payload_json": json.dumps(payload, ensure_ascii=False),
            "expires_at": expires,
        }
        if existing:
            self.db.execute(
                update(models.telegram_pending_inputs)
                .where(
                    models.telegram_pending_inputs.c.chat_id == str(chat_id),
                    models.telegram_pending_inputs.c.flow == "BUSINESS_REGISTRATION",
                )
                .values(**values)
            )
        else:
            self.db.execute(
                models.telegram_pending_inputs.insert().values(
                    chat_id=str(chat_id),
                    **values,
                )
            )
        self.db.commit()

    def _clear_business_registration(self, chat_id: str) -> None:
        self.db.execute(
            models.telegram_pending_inputs.delete().where(
                models.telegram_pending_inputs.c.chat_id == str(chat_id),
                models.telegram_pending_inputs.c.flow == "BUSINESS_REGISTRATION",
            )
        )
        self.db.commit()

    def _unlinked_menu(self, chat_id: str, message: dict) -> dict:
        if not self._is_private_chat(message, chat_id):
            return self._neutral(chat_id)
        if self._telegram_identity_has_link(chat_id):
            self.port.send_message(
                chat_id,
                "Esta cuenta de Telegram ya está asociada a un usuario o cliente. "
                "No puede registrar otro negocio desde esta cuenta.",
                self._mini_app_markup("Abrir Mini App"),
            )
            return {"ok": True}
        self.port.send_message(
            chat_id,
            "Bienvenido a Cotización Express. Si aún no tienes una cuenta vinculada, "
            "puedes registrar tu negocio desde aquí. El correo que ingreses será el usuario "
            "de acceso y no se verifica por correo; Telegram será la identidad inicial. "
            "Al finalizar, recibirás un enlace de un solo uso para definir una contraseña.",
            {
                "keyboard": [["🏢 Crear mi negocio"], ["❓ Ayuda"]],
                "resize_keyboard": True,
                "is_persistent": True,
            },
        )
        return {"ok": True}

    def _start_business_registration(self, chat_id: str, message: dict) -> dict:
        if not self._is_private_chat(message, chat_id):
            self.port.send_message(chat_id, "Por seguridad, registra el negocio en un chat privado con el bot.")
            return {"ok": True}
        if self._telegram_identity_has_link(chat_id):
            self.port.send_message(chat_id, "Esta cuenta de Telegram ya está asociada a un usuario o cliente.")
            return {"ok": True}
        pending = self.db.execute(
            select(models.telegram_pending_inputs).where(
                models.telegram_pending_inputs.c.chat_id == str(chat_id),
                models.telegram_pending_inputs.c.expires_at > utc_now(),
            )
        ).mappings().first()
        if pending and pending["flow"] != "BUSINESS_REGISTRATION":
            self.port.send_message(
                chat_id,
                "Ya tienes otra operación pendiente. Finalízala o espera a que venza antes de iniciar un registro.",
            )
            return {"ok": True}
        self._save_business_registration(chat_id, "razon_social", {})
        self.port.send_message(
            chat_id,
            "Vamos a registrar tu negocio. Escribe su nombre o razón social. "
            "El correo del administrador no se verificará; el acceso inicial quedará "
            "vinculado a este Telegram. Recibirás un enlace de un solo uso para definir "
            "la contraseña. "
            "Puedes cancelar en cualquier momento con /cancelar.",
        )
        return {"ok": True}

    def _handle_business_registration(self, chat_id: str, text: str, message: dict, pending) -> dict:
        if not self._is_private_chat(message, chat_id):
            self.port.send_message(chat_id, "Por seguridad, continúa el registro en un chat privado con el bot.")
            return {"ok": True}
        if self._telegram_identity_has_link(chat_id):
            self._clear_business_registration(chat_id)
            self.port.send_message(chat_id, "Esta cuenta de Telegram ya está asociada a un usuario o cliente.")
            return {"ok": True}

        normalized = text.strip()
        if normalized.lower() in {"/cancelar", "cancelar", "/cancel"}:
            self._clear_business_registration(chat_id)
            self.port.send_message(chat_id, "Registro cancelado. Escribe /menu si deseas volver a empezar.")
            return {"ok": True}

        payload = json.loads(pending["payload_json"] or "{}")
        step = pending["step"]
        if step == "confirm":
            if normalized.lower() not in {"confirmar", "si", "sí"}:
                self.port.send_message(chat_id, "Escribe CONFIRMAR para crear el negocio o /cancelar para salir.")
                return {"ok": True}
            try:
                result = TenantService(self.db, self.settings).create_telegram_tenant(
                    chat_id=chat_id,
                    razon_social=payload["razon_social"],
                    nit=payload["nit"],
                    email_contacto=payload["email_contacto"],
                    telefono_contacto=payload.get("telefono_contacto"),
                    direccion=payload.get("direccion"),
                    contacto_nombre=payload["admin_full_name"],
                    admin_email=payload["admin_email"],
                    admin_full_name=payload["admin_full_name"],
                )
            except ConflictError as error:
                self._clear_business_registration(chat_id)
                self.port.send_message(
                    chat_id,
                    f"No se pudo registrar: {error}. Escribe /crear_negocio para intentarlo de nuevo.",
                )
                return {"ok": True}
            self._clear_business_registration(chat_id)
            self.port.send_message(
                chat_id,
                f"Negocio «{payload['razon_social']}» creado y activo. "
                "Tu cuenta quedó vinculada como administrador del negocio. "
                f"Correo de acceso: {payload['admin_email']}. "
                "El correo no se verificó; Telegram es la identidad inicial. "
                "Usa el enlace de configuración para elegir una contraseña. "
                "También puedes abrir la Mini App con esta cuenta de Telegram.",
                {
                    "inline_keyboard": [
                        [{"text": "Crear contraseña", "url": result["password_setup_url"]}],
                        *(
                            [[{"text": "Abrir Mini App", "web_app": {"url": self.settings.telegram_mini_app_url}}]]
                            if self.settings.telegram_mini_app_url
                            else []
                        ),
                    ]
                },
            )
            return {"ok": True}

        optional_fields = {"telefono_contacto", "direccion"}
        if step in optional_fields and normalized.lower() in {"omitir", "ninguno", "-"}:
            payload[step] = None
        else:
            if not normalized:
                self.port.send_message(chat_id, "El dato es obligatorio. Escribe un valor o /cancelar.")
                return {"ok": True}
            if normalized.startswith("/") and normalized.lower() != "/omitir":
                self.port.send_message(
                    chat_id,
                    "Continúa con el dato solicitado o escribe /cancelar para salir.",
                )
                return {"ok": True}
            field_limits = {
                "razon_social": 200,
                "nit": 100,
                "email_contacto": 254,
                "telefono_contacto": 50,
                "direccion": 500,
                "contacto_nombre": 120,
                "admin_email": 254,
            }
            if len(normalized) > field_limits[step]:
                self.port.send_message(chat_id, "El dato es demasiado largo. Inténtalo de nuevo.")
                return {"ok": True}
            if step in {"email_contacto", "admin_email"} and not re.fullmatch(
                r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized
            ):
                self.port.send_message(chat_id, "Escribe un correo válido.")
                return {"ok": True}
            payload[step] = normalized.lower() if step in {"email_contacto", "admin_email"} else normalized

        next_steps = {
            "razon_social": ("nit", "Escribe la identificación tributaria o legal del negocio."),
            "nit": ("email_contacto", "Escribe el correo de contacto del negocio."),
            "email_contacto": ("telefono_contacto", "Escribe el teléfono de contacto o /omitir."),
            "telefono_contacto": ("direccion", "Escribe la dirección del negocio o /omitir."),
            "direccion": ("contacto_nombre", "Escribe el nombre de la persona administradora."),
            "contacto_nombre": ("admin_email", "Escribe el correo que usará para iniciar sesión."),
            "admin_email": ("confirm", ""),
        }
        next_step, prompt = next_steps[step]
        if next_step == "confirm":
            payload["admin_full_name"] = payload.pop("contacto_nombre")
            self._save_business_registration(chat_id, next_step, payload)
            self.port.send_message(
                chat_id,
                "Confirma los datos:\n"
                f"Negocio: {payload['razon_social']}\n"
                f"Identificación: {payload['nit']}\n"
                f"Correo de contacto: {payload['email_contacto']}\n"
                f"Administrador: {payload['admin_full_name']} ({payload['admin_email']})\n\n"
                "Escribe CONFIRMAR para crear el negocio o /cancelar para salir.",
            )
            return {"ok": True}

        self._save_business_registration(chat_id, next_step, payload)
        self.port.send_message(chat_id, prompt)
        return {"ok": True}

    def _context_for_internal(self, link, correlation_id: str = "telegram") -> TenantContext:
        user = self.db.execute(select(models.users).where(models.users.c.id == link["user_id"])).mappings().first()
        if not user:
            raise NotFoundError("Usuario no encontrado")
        return TenantContext(
            tenant_id=link["tenant_id"],
            user_id=user["id"],
            role=user["role"],
            correlation_id=correlation_id,
            must_change_password=bool(user["must_change_password"]),
        )

    def create_user_link_code(self, context: TenantContext, user_id: str) -> dict:
        self._ensure_enabled()
        user = self.db.execute(select(models.users).where(models.users.c.id == user_id, models.users.c.tenant_id == context.tenant_id)).mappings().first()
        if not user:
            raise NotFoundError("Usuario no encontrado")
        code = TokenService.opaque(16)
        expires = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat().replace("+00:00", "Z")
        chat_key = f"ulink:{TokenService.sha256(code)}"
        self.db.execute(models.telegram_pending_inputs.delete().where(models.telegram_pending_inputs.c.chat_id == chat_key))
        self.db.execute(models.telegram_pending_inputs.insert().values(chat_id=chat_key, delivery_id=None, action="USER_LINK", flow="USER_LINK", step="PENDING", payload_json=json.dumps({"user_id": user_id, "tenant_id": context.tenant_id}), expires_at=expires))
        self.db.commit()
        username = self.settings.telegram_bot_username or "bot"
        return {"deep_link": f"https://t.me/{username}?start=ulink_{code}", "expires_at": expires}

    def create_link(self, context: TenantContext, customer_id: str) -> dict:
        self._ensure_enabled()
        customer = self._customer(context.tenant_id, customer_id)
        now = utc_now()
        self.db.execute(update(models.telegram_link_codes).where(models.telegram_link_codes.c.tenant_id == context.tenant_id, models.telegram_link_codes.c.customer_id == customer_id, models.telegram_link_codes.c.used_at.is_(None)).values(used_at=now))
        code = TokenService.opaque(16)
        expires = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat().replace("+00:00", "Z")
        self.db.execute(models.telegram_link_codes.insert().values(id=TokenService.uuid4(), tenant_id=context.tenant_id, customer_id=customer_id, code_hash=TokenService.sha256(code), expires_at=expires, created_by=context.user_id, created_at=now))
        AuditService(AuditRepository(self.db), context.correlation_id).record(context, "TELEGRAM_LINK_CREATED", "customer", customer_id, after={"customer": customer["nombre"]})
        self.db.commit()
        username = self.settings.telegram_bot_username or "bot"
        return {"deep_link": f"https://t.me/{username}?start={code}", "expires_at": expires}

    def unlink(self, context: TenantContext, customer_id: str) -> None:
        self._customer(context.tenant_id, customer_id)
        self.db.execute(update(models.telegram_customer_links).where(models.telegram_customer_links.c.tenant_id == context.tenant_id, models.telegram_customer_links.c.customer_id == customer_id).values(status="NONE", blocked_at=utc_now(), updated_at=utc_now()))
        AuditService(AuditRepository(self.db), context.correlation_id).record(context, "TELEGRAM_UNLINKED", "customer", customer_id)
        self.db.commit()

    def send_quote(self, context: TenantContext, quote_id: str, expected: int, idempotency_key: str) -> dict:
        self._ensure_enabled()
        quote = self.db.execute(select(models.quote_versions).where(models.quote_versions.c.tenant_id == context.tenant_id, models.quote_versions.c.id == quote_id)).mappings().first()
        if not quote:
            raise NotFoundError("Cotización no encontrada")
        if int(quote["version"]) != expected:
            from app.domain.errors import VersionConflict
            raise VersionConflict("La versión no coincide")
        if quote["status"] != "EMITIDA":
            raise ConflictError("La cotización debe estar emitida")
        link = self.db.execute(select(models.telegram_customer_links).where(models.telegram_customer_links.c.tenant_id == context.tenant_id, models.telegram_customer_links.c.customer_id == quote["customer_id"], models.telegram_customer_links.c.status == "LINKED")).mappings().first()
        if not link:
            raise TelegramNotLinked("El cliente no está vinculado a Telegram")
        document = self.db.execute(select(models.quote_documents).where(models.quote_documents.c.tenant_id == context.tenant_id, models.quote_documents.c.quote_version_id == quote_id)).mappings().first()
        if not document:
            raise ConflictError("La cotización no tiene PDF")
        sharing = SharingService(self.db, self.settings.public_base_url)
        public_link = sharing.create_public_link(context, quote_id, "TELEGRAM_SEND")
        short_code = TokenService.short_code()
        delivery_id = TokenService.uuid4()
        now = utc_now()
        self.db.execute(models.telegram_deliveries.insert().values(id=delivery_id, tenant_id=context.tenant_id, quote_id=quote_id, quote_version_id=quote_id, customer_id=quote["customer_id"], chat_id=link["chat_id"], short_code=short_code, status="PENDING", created_at=now))
        self.db.commit()
        try:
            sent = self.port.send_document(link["chat_id"], f"{document['quote_number']}.pdf", document["pdf_blob"], caption=f"Cotización {document['quote_number']}")
        except Exception as exc:
            self._mark_blocked_if_forbidden(link, str(exc))
            raise
        markup = {"inline_keyboard": [[{"text": "Aceptar", "callback_data": f"ce:ok:{short_code}"}, {"text": "Rechazar", "callback_data": f"ce:no:{short_code}"}, {"text": "Solicitar ajuste", "callback_data": f"ce:aj:{short_code}"}], [{"text": "Ver cotización", "url": public_link["public_url"]}]]}
        try:
            self.port.send_message(link["chat_id"], f"Cotización {document['quote_number']}. Total: {quote['total_cents'] / 100:.2f} COP", markup)
        except Exception as exc:
            self._mark_blocked_if_forbidden(link, str(exc))
            raise
        share = sharing.share(context, quote_id, expected, "TELEGRAM", link["chat_id"], "Envío por bot")
        self.db.execute(update(models.telegram_deliveries).where(models.telegram_deliveries.c.id == delivery_id).values(status="DELIVERED", document_message_id=str(sent.get("message_id"))))
        self.db.execute(update(models.sharing_records).where(models.sharing_records.c.tenant_id == context.tenant_id, models.sharing_records.c.quote_version_id == quote_id, models.sharing_records.c.channel == "TELEGRAM").values(provider_verified=1, message_id=str(sent.get("message_id"))))
        AuditService(AuditRepository(self.db), context.correlation_id).record(context, "TELEGRAM_SENT", "quote_version", quote_id, after={"message_id": str(sent.get("message_id"))})
        self.db.commit()
        return {"share_id": delivery_id, "channel": "TELEGRAM", "delivered_at": utc_now()}

    def _enqueue_outbox(self, tenant_id: str, event_type: str, chat_id: str | None, payload: dict, recipient_user_id: str | None = None) -> None:
        now = utc_now()
        event_key = f"{event_type}:{tenant_id}:{chat_id}:{payload.get('quote_id','')}:{payload.get('occurred_at', now)}"
        self.db.execute(sqlite_insert(models.notification_outbox).values(id=TokenService.uuid4(), tenant_id=tenant_id, event_key=event_key[:200], event_type=event_type, recipient_chat_id=str(chat_id) if chat_id else None, recipient_user_id=recipient_user_id, payload_json=json.dumps(payload, ensure_ascii=False), status="PENDING", attempts=0, next_attempt_at=now, last_error=None, sent_at=None, created_at=now, updated_at=now).on_conflict_do_nothing(index_elements=["event_key"]))

    def _mark_blocked_if_forbidden(self, link, error: str) -> None:
        if "403" not in str(error):
            return
        now = utc_now()
        self.db.execute(update(models.telegram_customer_links).where(models.telegram_customer_links.c.tenant_id == link["tenant_id"], models.telegram_customer_links.c.customer_id == link["customer_id"]).values(status="BLOCKED", blocked_at=now, updated_at=now))
        self._enqueue_outbox(link["tenant_id"], "TELEGRAM_BLOCKED", None, {"customer_id": link["customer_id"], "error": "403"}, recipient_user_id=None)
        self.db.commit()

    def _answer(self, callback_id: str | None, text: str = "") -> None:
        if callback_id:
            try:
                self.port.answer_callback(callback_id, text)
            except Exception:
                pass

    def _neutral(self, chat_id: str) -> dict:
        self.port.send_message(
            chat_id,
            "Si eres empleado, abre la Mini App e inicia sesión con tu correo y contraseña. "
            "Si eres cliente, solicita al vendedor tu enlace personal de Telegram.",
            self._mini_app_markup("Abrir Mini App"),
        )
        return {"ok": True}

    def _is_duplicate_callback(self, callback_id: str) -> bool:
        if not callback_id:
            return False
        key = f"tgcb:{callback_id}"
        exists = self.db.execute(select(models.telegram_state.c.key).where(models.telegram_state.c.key == key)).scalar_one_or_none()
        if exists:
            return True
        self.db.execute(sqlite_insert(models.telegram_state).values(key=key, value=utc_now()).on_conflict_do_nothing())
        self.db.commit()
        return False

    def handle_webhook(self, payload: dict) -> dict:
        self._ensure_enabled()
        callback = payload.get("callback_query") or {}
        message = payload.get("message") or callback.get("message") or {}
        chat_id = str(((message.get("chat") or {}).get("id")) or "")
        text = (message.get("text") or "").strip()
        callback_id = callback.get("id")
        if callback_id and self._is_duplicate_callback(str(callback_id)):
            self._answer(str(callback_id), "Ya procesado")
            return {"ok": True}

        if text.startswith("/start"):
            parts = text.split(" ", 1)
            if len(parts) == 2:
                arg = parts[1].strip()
                if arg.startswith("ulink_"):
                    return self._handle_user_link(chat_id, arg.removeprefix("ulink_"), message)
                return self._handle_customer_link(chat_id, arg, message)
            text = "/menu"

        if text.startswith("/vincular"):
            code = text.split(" ", 1)[1].strip() if " " in text else ""
            if code:
                return self._handle_user_link(chat_id, code, message)
            self.port.send_message(chat_id, "Envía /vincular <código> para asociar tu usuario interno.")
            return {"ok": True}

        internal = self._internal_link(chat_id)
        customer = self._customer_link(chat_id)
        if callback:
            if str(callback.get("data", "")).startswith("q:"):
                return self._handle_quote_callback(
                    callback,
                    chat_id,
                    self._context_for_internal(internal) if internal else None,
                )
            return self._handle_callback(callback, chat_id, internal, customer)
        if internal or customer:
            if self._business_registration_pending(chat_id):
                self._clear_business_registration(chat_id)
        else:
            registration = self._business_registration_pending(chat_id)
            if registration:
                return self._handle_business_registration(chat_id, text, message, registration)

        pending_response = self.db.execute(
            select(models.telegram_pending_inputs).where(
                models.telegram_pending_inputs.c.chat_id == chat_id,
                models.telegram_pending_inputs.c.flow == "RESPONSE",
                models.telegram_pending_inputs.c.expires_at > utc_now(),
            )
        ).mappings().first()
        if pending_response:
            return self._handle_customer_command(chat_id, text, customer)
        if not internal and not customer:
            if self._intent(text) == "create_business":
                return self._start_business_registration(chat_id, message)
            if self._intent(text) in {"menu", "help"}:
                return self._unlinked_menu(chat_id, message)
            return self._unlinked_menu(chat_id, message)
        if internal:
            return self._handle_internal_command(chat_id, text, internal, message)
        return self._handle_customer_command(chat_id, text, customer)

    def _handle_customer_link(self, chat_id: str, code: str, message: dict) -> dict:
        row = self.db.execute(select(models.telegram_link_codes).where(models.telegram_link_codes.c.code_hash == TokenService.sha256(code), models.telegram_link_codes.c.used_at.is_(None), models.telegram_link_codes.c.expires_at > utc_now())).mappings().first()
        if not row:
            self.port.send_message(chat_id, "No fue posible vincular la cuenta. Solicite un nuevo enlace.")
            self.db.commit()
            return {"ok": True}
        tenant = self.db.execute(select(models.tenants.c.razon_social).where(models.tenants.c.id == row["tenant_id"])).scalar_one_or_none()
        now = utc_now()
        self.db.execute(sqlite_insert(models.telegram_customer_links).values(tenant_id=row["tenant_id"], customer_id=row["customer_id"], chat_id=chat_id, telegram_username=message.get("from", {}).get("username"), status="LINKED", linked_at=now, created_at=now, updated_at=now).on_conflict_do_update(index_elements=["tenant_id", "customer_id"], set_={"chat_id": chat_id, "status": "LINKED", "linked_at": now, "blocked_at": None, "updated_at": now}))
        self.db.execute(update(models.telegram_link_codes).where(models.telegram_link_codes.c.id == row["id"]).values(used_at=now))
        self.port.send_message(
            chat_id,
            f"Vinculado con {tenant or 'Cotización Express'}. Usa los botones del mensaje para responder cotizaciones.",
            self._customer_menu_markup(),
        )
        self.db.commit()
        return {"ok": True}

    def _handle_user_link(self, chat_id: str, code: str, message: dict) -> dict:
        code_hash = TokenService.sha256(code)
        chat_key = f"ulink:{code_hash}"
        row = self.db.execute(select(models.telegram_pending_inputs).where(models.telegram_pending_inputs.c.chat_id == chat_key, models.telegram_pending_inputs.c.flow == "USER_LINK", models.telegram_pending_inputs.c.expires_at > utc_now())).mappings().first()
        if not row:
            self.port.send_message(chat_id, "Código inválido o vencido.")
            self.db.commit()
            return {"ok": True}
        payload = json.loads(row["payload_json"] or "{}")
        user_id = payload.get("user_id")
        user = self.db.execute(select(models.users).where(models.users.c.id == user_id)).mappings().first()
        if not user:
            self.port.send_message(chat_id, "Código inválido.")
            return {"ok": True}
        now = utc_now()
        self.db.execute(sqlite_insert(models.telegram_user_links).values(tenant_id=user["tenant_id"], user_id=user["id"], chat_id=chat_id, telegram_username=message.get("from", {}).get("username"), status="LINKED", linked_at=now, blocked_at=None, created_at=now, updated_at=now).on_conflict_do_update(index_elements=["chat_id"], set_={"tenant_id": user["tenant_id"], "user_id": user["id"], "status": "LINKED", "linked_at": now, "blocked_at": None, "updated_at": now}))
        self.db.execute(update(models.telegram_pending_inputs).where(models.telegram_pending_inputs.c.chat_id == chat_key).values(expires_at=now))
        linked = self._internal_link(chat_id)
        if linked:
            self._send_internal_menu(
                chat_id,
                self._context_for_internal(linked),
                "Usuario vinculado correctamente. Estas son las opciones disponibles para tu rol.",
            )
        else:
            self.port.send_message(chat_id, "Usuario interno vinculado correctamente.")
        self.db.commit()
        return {"ok": True}

    def _handle_internal_command(self, chat_id: str, text: str, link, message: dict) -> dict:
        context = self._context_for_internal(link)
        if context.must_change_password:
            self._send_internal_menu(chat_id, context, "")
            return {"ok": True}
        pending = self._pending_quote_flow(chat_id)
        if pending and pending["step"] == "QUANTITY":
            return self._handle_quote_quantity(chat_id, context, text)
        if pending and text.strip().lower() in {"cancelar", "cancel", "/cancelar"}:
            self._clear_quote_flow(chat_id)
            self._send_internal_menu(chat_id, context, "Creación de cotización cancelada.")
            return {"ok": True}

        intent = self._intent(text)
        if intent == "create_business":
            self.port.send_message(
                chat_id,
                "Las cuentas internas ya vinculadas no pueden registrar otro negocio.",
                self._menu_markup(context.role),
            )
            return {"ok": True}
        if intent in {"menu", "help"}:
            self._send_internal_menu(
                chat_id,
                context,
                "Estas son las opciones disponibles para tu rol. También puedes escribir qué necesitas.",
            )
            return {"ok": True}
        if intent == "quotes":
            statement = select(models.quote_versions).where(
                models.quote_versions.c.tenant_id == context.tenant_id,
                models.quote_versions.c.deleted_at.is_(None),
            )
            if context.role == "SELLER":
                statement = statement.where(models.quote_versions.c.seller_id == context.user_id)
            rows = self.db.execute(
                statement.order_by(models.quote_versions.c.created_at.desc()).limit(5)
            ).mappings().all()
            if not rows:
                self._send_internal_menu(chat_id, context, "No hay cotizaciones disponibles para tu cuenta.")
            else:
                msg = "\n".join(
                    f"• {row['id'][:8]} · {row['status']} · ${int(row['total_cents']) / 100:.2f} COP"
                    for row in rows
                )
                self._send_internal_menu(chat_id, context, msg)
            self.db.commit()
            return {"ok": True}
        if intent == "new_quote":
            return self._start_quote_flow(chat_id, context)
        if intent == "users":
            if context.role != "BUSINESS_ADMIN":
                self._send_internal_menu(chat_id, context, "No tienes permiso para gestionar usuarios.")
                return {"ok": True}
            self._open_app(chat_id, context, "Gestionar usuarios", "usuarios")
            return {"ok": True}
        if intent == "customers":
            self._open_app(chat_id, context, "Clientes", "clientes")
            return {"ok": True}
        if intent == "settings":
            if context.role != "BUSINESS_ADMIN":
                self._send_internal_menu(chat_id, context, "No tienes permiso para configurar el negocio.")
                return {"ok": True}
            self._open_app(chat_id, context, "Configuración", "configuracion")
            return {"ok": True}
        if intent == "reports":
            if context.role != "BUSINESS_ADMIN":
                self._send_internal_menu(chat_id, context, "No tienes permiso para ver los reportes.")
                return {"ok": True}
            self._open_app(chat_id, context, "Reportes", "reportes")
            return {"ok": True}
        if intent == "catalog":
            if context.role != "BUSINESS_ADMIN":
                self._send_internal_menu(chat_id, context, "No tienes permiso para gestionar el catálogo.")
                return {"ok": True}
            self._open_app(chat_id, context, "Catálogo", "catalogo")
            return {"ok": True}
        if intent == "app":
            self._open_app(chat_id, context, "Cotización Express", "")
            return {"ok": True}
        self._send_internal_menu(
            chat_id,
            context,
            "No reconocí esa solicitud. Elige una opción del menú o descríbela de otra forma.",
        )
        self.db.commit()
        return {"ok": True}

    def _handle_customer_command(self, chat_id: str, text: str, link) -> dict:
        pending = self.db.execute(
            select(models.telegram_pending_inputs)
            .where(
                models.telegram_pending_inputs.c.chat_id == str(chat_id),
                models.telegram_pending_inputs.c.flow == "RESPONSE",
                models.telegram_pending_inputs.c.expires_at > utc_now(),
            )
        ).mappings().first()
        if pending:
            payload = json.loads(pending["payload_json"] or "{}")
            if pending["step"] == "CONFIRM_ACCEPT":
                answer = text.strip().upper()
                if answer == "SI":
                    PublicQuoteService(self.db).respond(token=None, response_type="ACEPTAR", note="Confirmado por Telegram", occurred_at=utc_now(), channel="TELEGRAM", idempotency_key=f"tg-confirm:{pending['delivery_id']}", quote_id=payload.get("quote_id"), tenant_id=payload.get("tenant_id"))
                    self.port.send_message(chat_id, "Aceptación registrada.")
                elif answer == "NO":
                    self.port.send_message(chat_id, "Acción cancelada.")
                else:
                    self.port.send_message(chat_id, "Responde SI para aceptar o NO para cancelar.")
                    self.db.commit()
                    return {"ok": True}
                self.db.execute(update(models.telegram_pending_inputs).where(models.telegram_pending_inputs.c.chat_id == pending["chat_id"]).values(expires_at=utc_now()))
                self.db.commit()
                return {"ok": True}
            if pending["step"] == "AWAIT_REASON":
                note = text.strip()
                if len(note) > 500:
                    self.port.send_message(chat_id, "El motivo no puede superar 500 caracteres.")
                    self.db.commit()
                    return {"ok": True}
                if not note:
                    self.port.send_message(chat_id, "Debes indicar un motivo.")
                    self.db.commit()
                    return {"ok": True}
                PublicQuoteService(self.db).respond(token=None, response_type=payload.get("action"), note=note, occurred_at=utc_now(), channel="TELEGRAM", idempotency_key=f"tg-reason:{pending['delivery_id']}", quote_id=payload.get("quote_id"), tenant_id=payload.get("tenant_id"))
                self.db.execute(update(models.telegram_pending_inputs).where(models.telegram_pending_inputs.c.chat_id == pending["chat_id"]).values(expires_at=utc_now()))
                self.port.send_message(chat_id, "Respuesta registrada.")
                self.db.commit()
                return {"ok": True}
        if self._intent(text) == "create_business":
            self.port.send_message(
                chat_id,
                "Una cuenta de Telegram asociada a un cliente no puede registrar un negocio.",
                self._customer_menu_markup(),
            )
            self.db.commit()
            return {"ok": True}
        if self._intent(text) in {"menu", "help"}:
            self.port.send_message(
                chat_id,
                "Puedes consultar las cotizaciones que te envíen y responder con los botones de cada mensaje.",
                self._customer_menu_markup(),
            )
        else:
            self.port.send_message(
                chat_id,
                "No reconocí esa solicitud. Usa los botones del mensaje de cotización o escribe «ayuda».",
                self._customer_menu_markup(),
            )
        self.db.commit()
        return {"ok": True}

    def _handle_callback(self, callback: dict, chat_id: str, internal, customer) -> dict:
        data = callback.get("data", "")
        callback_id = callback.get("id")
        parts = data.split(":")
        if len(parts) != 3 or parts[0] != "ce":
            self._answer(callback_id, "Acción no válida")
            self.db.commit()
            return {"ok": True}
        action, short_code = parts[1], parts[2]
        delivery = self.db.execute(select(models.telegram_deliveries).where(models.telegram_deliveries.c.short_code == short_code)).mappings().first()
        if not delivery:
            self._answer(callback_id, "Cotización no encontrada")
            self.db.commit()
            return {"ok": True}
        if str(delivery["chat_id"]) != str(chat_id):
            self._answer(callback_id, "No autorizado")
            self.port.send_message(chat_id, "No fue posible procesar la acción.")
            self.db.commit()
            return {"ok": True}
        if action == "ok":
            now = utc_now()
            expires = (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat().replace("+00:00", "Z")
            self.db.execute(models.telegram_pending_inputs.delete().where(models.telegram_pending_inputs.c.chat_id == str(chat_id)))
            self.db.execute(models.telegram_pending_inputs.insert().values(chat_id=str(chat_id), delivery_id=delivery['id'], action='ACEPTAR', flow='RESPONSE', step='CONFIRM_ACCEPT', payload_json=json.dumps({'action':'ACEPTAR','quote_id':delivery['quote_version_id'],'tenant_id':delivery['tenant_id'],'customer_id':delivery['customer_id']}), expires_at=expires))
            self.port.send_message(chat_id, "Confirma la aceptación respondiendo SI o escribiendo NO para cancelar.", {"force_reply": True})
            self._answer(callback_id, "Confirma la aceptación")
            self.db.commit()
            return {"ok": True}
        if action in {"no", "aj"}:
            resp_type = "RECHAZAR" if action == "no" else "AJUSTAR"
            now = utc_now()
            expires = (datetime.now(timezone.utc) + timedelta(minutes=10)).isoformat().replace("+00:00", "Z")
            self.db.execute(models.telegram_pending_inputs.delete().where(models.telegram_pending_inputs.c.chat_id == str(chat_id)))
            self.db.execute(models.telegram_pending_inputs.insert().values(chat_id=str(chat_id), delivery_id=delivery['id'], action=resp_type, flow='RESPONSE', step='AWAIT_REASON', payload_json=json.dumps({'action':resp_type,'quote_id':delivery['quote_version_id'],'tenant_id':delivery['tenant_id'],'customer_id':delivery['customer_id']}), expires_at=expires))
            self.port.send_message(chat_id, "Escribe el motivo (máximo 500 caracteres).", {"force_reply": True})
            self._answer(callback_id, "Escribe el motivo")
            self.db.commit()
            return {"ok": True}
        self._answer(callback_id, "Acción no válida")
        self.db.commit()
        return {"ok": True}

    def _verified_init_data_user(self, init_data: str) -> dict:
        self._ensure_enabled()
        if not self.settings.telegram_bot_token:
            raise UnauthorizedError("Telegram no configurado")
        pairs = dict(parse_qsl(init_data, keep_blank_values=True))
        received_hash = pairs.pop("hash", None)
        if not received_hash:
            raise UnauthorizedError("initData inválido")
        data_check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
        secret = hmac.new(b"WebAppData", self.settings.telegram_bot_token.get_secret_value().encode(), hashlib.sha256).digest()
        calc = hmac.new(secret, data_check.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(calc, received_hash):
            raise UnauthorizedError("initData inválido")
        try:
            auth_date = int(pairs.get("auth_date", "0"))
            user = json.loads(pairs.get("user", ""))
        except (TypeError, ValueError):
            raise UnauthorizedError("initData inválido") from None
        if abs(int(datetime.now(timezone.utc).timestamp()) - auth_date) > 86400:
            raise UnauthorizedError("initData expirado")
        if not isinstance(user, dict) or user.get("id") is None:
            raise UnauthorizedError("initData inválido")
        return user

    def validate_init_data(self, init_data: str) -> dict:
        user = self._verified_init_data_user(init_data)
        chat_id = str(user.get("id"))
        link = self._internal_link(chat_id)
        if not link:
            raise UnauthorizedError("Usuario no vinculado")
        ctx = self._context_for_internal(link, "telegram-miniapp")
        session_token = TokenService.opaque(24)
        csrf = TokenService.opaque(16)
        expires = (
            datetime.now(timezone.utc) + timedelta(hours=self.settings.session_ttl_hours)
        ).isoformat().replace("+00:00", "Z")
        self.db.execute(models.sessions.insert().values(id=TokenService.uuid4(), user_id=ctx.user_id, token_hash=TokenService.sha256(session_token), csrf_token_hash=TokenService.sha256(csrf), expires_at=expires, revoked_at=None, created_at=utc_now()))
        self.db.commit()
        return {"session_token": session_token, "csrf_token": csrf, "tenant_id": ctx.tenant_id, "role": ctx.role}
