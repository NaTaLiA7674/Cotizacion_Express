from __future__ import annotations

import hashlib
import hmac
import json
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qsl

from sqlalchemy import and_, select, update
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.application.audit_service import AuditService
from app.application.public_quote_service import PublicQuoteService
from app.application.sharing_service import SharingService
from app.application.tenant_context import TenantContext
from app.domain.errors import ConflictError, ForbiddenError, NotFoundError, TelegramDisabled, TelegramNotLinked, UnauthorizedError
from app.domain.ports import TelegramPort
from app.domain.token import TokenService
from app.infrastructure.db import models
from app.infrastructure.db.repositories import AuditRepository
from app.infrastructure.db.session import utc_now
from app.settings import Settings

COMMANDS = [
    {"command": "start", "description": "Iniciar o vincular"},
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

    def _context_for_internal(self, link, correlation_id: str = "telegram") -> TenantContext:
        user = self.db.execute(select(models.users).where(models.users.c.id == link["user_id"])).mappings().first()
        if not user:
            raise NotFoundError("Usuario no encontrado")
        return TenantContext(tenant_id=link["tenant_id"], user_id=user["id"], role=user["role"], correlation_id=correlation_id)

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
        self.port.send_message(chat_id, "No pude identificar tu cuenta. Usa /start con un enlace de vinculación o solicita ayuda al administrador.")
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
            self.port.send_message(
                chat_id,
                "Bienvenido a Cotización Express. Usa /ayuda para ver comandos."
                if self.settings.telegram_mini_app_url
                else "Bot conectado. Configura TELEGRAM_MINI_APP_URL con el origen HTTPS de la Mini App para abrir la aplicación.",
                self._mini_app_markup("Abrir Cotización Express"),
            )
            return {"ok": True}

        if text == "/ayuda":
            self.port.send_message(
                chat_id,
                (
                    "Comandos: /start /mis_cotizaciones /nueva /ayuda /configurar /vincular. "
                    + (
                        "Abre la aplicación completa desde el botón de abajo o el menú del bot."
                        if self.settings.telegram_mini_app_url
                        else "La Mini App requiere configurar TELEGRAM_MINI_APP_URL."
                    )
                ),
                self._mini_app_markup("Abrir aplicación"),
            )
            return {"ok": True}

        if text.startswith("/vincular"):
            code = text.split(" ", 1)[1].strip() if " " in text else ""
            if code:
                return self._handle_user_link(chat_id, code, message)
            self.port.send_message(chat_id, "Envía /vincular <código> para asociar tu usuario interno.")
            return {"ok": True}

        internal = self._internal_link(chat_id)
        customer = self._customer_link(chat_id)
        if callback:
            return self._handle_callback(callback, chat_id, internal, customer)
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
            return self._neutral(chat_id)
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
        self.port.send_message(chat_id, f"Vinculado con {tenant or 'Cotización Express'}.")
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
        self.port.send_message(chat_id, "Usuario interno vinculado correctamente.")
        self.db.commit()
        return {"ok": True}

    def _handle_internal_command(self, chat_id: str, text: str, link, message: dict) -> dict:
        context = self._context_for_internal(link)
        if text == "/mis_cotizaciones":
            rows = self.db.execute(select(models.quote_versions).where(models.quote_versions.c.tenant_id == context.tenant_id, models.quote_versions.c.deleted_at.is_(None)).order_by(models.quote_versions.c.created_at.desc()).limit(5)).mappings().all()
            if not rows:
                button_label, path = (
                    ("Crear cotización", "cotizaciones/nueva")
                    if context.role == "SELLER"
                    else ("Ver cotizaciones", "cotizaciones")
                )
                self.port.send_message(
                    chat_id,
                    "No hay cotizaciones.",
                    self._mini_app_markup(button_label, path),
                )
            else:
                msg = "\n".join([f"- {r['id'][:8]} {r['status']} ${int(r['total_cents'])/100:.2f}" for r in rows])
                self.port.send_message(chat_id, msg, self._mini_app_markup("Ver cotizaciones", "cotizaciones"))
            self.db.commit()
            return {"ok": True}
        if text == "/configurar":
            if context.role != "BUSINESS_ADMIN":
                self.port.send_message(chat_id, "No tienes permisos para configurar.")
            else:
                self.port.send_message(
                    chat_id,
                    "Abre la Mini App para configurar el negocio."
                    if self.settings.telegram_mini_app_url
                    else "Configura TELEGRAM_MINI_APP_URL para usar la Mini App.",
                    self._mini_app_markup("Configurar negocio", "configuracion"),
                )
            self.db.commit()
            return {"ok": True}
        if text == "/nueva":
            if context.role != "SELLER":
                self.port.send_message(chat_id, "Solo los vendedores pueden crear cotizaciones.")
                self.db.commit()
                return {"ok": True}
            self.port.send_message(
                chat_id,
                "Abre la Mini App para crear y emitir una cotización."
                if self.settings.telegram_mini_app_url
                else "Configura TELEGRAM_MINI_APP_URL para usar la Mini App.",
                self._mini_app_markup("Nueva cotización", "cotizaciones/nueva"),
            )
            self.db.commit()
            return {"ok": True}
        self.port.send_message(chat_id, "Comando no reconocido. Usa /ayuda.")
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
        if text == "/ayuda":
            self.port.send_message(chat_id, "Puedes responder cotizaciones con los botones o solicitar ajuste.")
        else:
            self.port.send_message(chat_id, "Usa los botones del mensaje de cotización para responder.")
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
