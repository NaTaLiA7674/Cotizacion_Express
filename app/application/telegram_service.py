from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.application.audit_service import AuditService
from app.application.public_quote_service import PublicQuoteService
from app.application.sharing_service import SharingService
from app.application.tenant_context import TenantContext
from app.domain.errors import ConflictError, NotFoundError, TelegramDisabled, TelegramNotLinked
from app.domain.ports import TelegramPort
from app.domain.token import TokenService
from app.infrastructure.db import models
from app.infrastructure.db.repositories import AuditRepository
from app.infrastructure.db.session import utc_now
from app.settings import Settings


class TelegramService:
    def __init__(self, db: Session, settings: Settings, port: TelegramPort) -> None:
        self.db = db
        self.settings = settings
        self.port = port

    def _ensure_enabled(self) -> None:
        if not self.settings.telegram_enabled:
            raise TelegramDisabled("Telegram no está habilitado")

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

    def create_link(self, context: TenantContext, customer_id: str) -> dict:
        self._ensure_enabled()
        customer = self._customer(context.tenant_id, customer_id)
        now = utc_now()
        self.db.execute(
            update(models.telegram_link_codes)
            .where(
                models.telegram_link_codes.c.tenant_id == context.tenant_id,
                models.telegram_link_codes.c.customer_id == customer_id,
                models.telegram_link_codes.c.used_at.is_(None),
            )
            .values(used_at=now)
        )
        code = TokenService.opaque(16)
        expires = (datetime.now(timezone.utc) + timedelta(hours=24)).isoformat().replace("+00:00", "Z")
        self.db.execute(
            models.telegram_link_codes.insert().values(
                id=TokenService.uuid4(),
                tenant_id=context.tenant_id,
                customer_id=customer_id,
                code_hash=TokenService.sha256(code),
                expires_at=expires,
                created_by=context.user_id,
                created_at=now,
            )
        )
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context, "TELEGRAM_LINK_CREATED", "customer", customer_id, after={"customer": customer["nombre"]}
        )
        self.db.commit()
        username = self.settings.telegram_bot_username or "bot"
        return {"deep_link": f"https://t.me/{username}?start={code}", "expires_at": expires}

    def unlink(self, context: TenantContext, customer_id: str) -> None:
        self._customer(context.tenant_id, customer_id)
        self.db.execute(
            update(models.telegram_customer_links)
            .where(
                models.telegram_customer_links.c.tenant_id == context.tenant_id,
                models.telegram_customer_links.c.customer_id == customer_id,
            )
            .values(status="NONE", blocked_at=utc_now(), updated_at=utc_now())
        )
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context, "TELEGRAM_UNLINKED", "customer", customer_id
        )
        self.db.commit()

    def send_quote(self, context: TenantContext, quote_id: str, expected: int, idempotency_key: str) -> dict:
        self._ensure_enabled()
        quote = self.db.execute(
            select(models.quote_versions).where(
                models.quote_versions.c.tenant_id == context.tenant_id, models.quote_versions.c.id == quote_id
            )
        ).mappings().first()
        if not quote:
            raise NotFoundError("Cotización no encontrada")
        if int(quote["version"]) != expected:
            from app.domain.errors import VersionConflict

            raise VersionConflict("La versión no coincide")
        if quote["status"] != "EMITIDA":
            raise ConflictError("La cotización debe estar emitida")
        link = self.db.execute(
            select(models.telegram_customer_links).where(
                models.telegram_customer_links.c.tenant_id == context.tenant_id,
                models.telegram_customer_links.c.customer_id == quote["customer_id"],
                models.telegram_customer_links.c.status == "LINKED",
            )
        ).mappings().first()
        if not link:
            raise TelegramNotLinked("El cliente no está vinculado a Telegram")
        document = self.db.execute(
            select(models.quote_documents).where(
                models.quote_documents.c.tenant_id == context.tenant_id,
                models.quote_documents.c.quote_version_id == quote_id,
            )
        ).mappings().first()
        if not document:
            raise ConflictError("La cotización no tiene PDF")
        sharing = SharingService(self.db, self.settings.public_base_url)
        public_link = sharing.create_public_link(context, quote_id, "TELEGRAM_SEND")
        short_code = TokenService.short_code()
        delivery_id = TokenService.uuid4()
        now = utc_now()
        self.db.execute(
            models.telegram_deliveries.insert().values(
                id=delivery_id,
                tenant_id=context.tenant_id,
                quote_id=quote_id,
                quote_version_id=quote_id,
                customer_id=quote["customer_id"],
                chat_id=link["chat_id"],
                short_code=short_code,
                status="PENDING",
                created_at=now,
            )
        )
        self.db.commit()
        sent = self.port.send_document(
            link["chat_id"],
            f"{document['quote_number']}.pdf",
            document["pdf_blob"],
            caption=f"Cotización {document['quote_number']}",
        )
        markup = {
            "inline_keyboard": [
                [
                    {"text": "Aceptar", "callback_data": f"ce:ok:{short_code}"},
                    {"text": "Rechazar", "callback_data": f"ce:no:{short_code}"},
                    {"text": "Solicitar ajuste", "callback_data": f"ce:aj:{short_code}"},
                ],
                [{"text": "Ver en web", "url": public_link["public_url"]}],
            ]
        }
        self.port.send_message(
            link["chat_id"],
            f"Cotización {document['quote_number']}. Total: {quote['total_cents'] / 100:.2f} COP",
            markup,
        )
        share = sharing.share(context, quote_id, expected, "TELEGRAM", link["chat_id"], "Envío por bot")
        self.db.execute(
            update(models.telegram_deliveries)
            .where(models.telegram_deliveries.c.id == delivery_id)
            .values(status="DELIVERED", document_message_id=str(sent.get("message_id")))
        )
        self.db.execute(
            update(models.sharing_records)
            .where(
                models.sharing_records.c.tenant_id == context.tenant_id,
                models.sharing_records.c.quote_version_id == quote_id,
                models.sharing_records.c.channel == "TELEGRAM",
            )
            .values(provider_verified=1, message_id=str(sent.get("message_id")))
        )
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context, "TELEGRAM_SENT", "quote_version", quote_id, after={"message_id": str(sent.get("message_id"))}
        )
        self.db.commit()
        return {"share_id": delivery_id, "channel": "TELEGRAM", "delivered_at": utc_now()}

    def handle_webhook(self, payload: dict) -> dict:
        message = payload.get("message") or {}
        text = message.get("text", "")
        chat_id = str(message.get("chat", {}).get("id", ""))
        if text.startswith("/start "):
            code = text.split(" ", 1)[1].strip()
            row = self.db.execute(
                select(models.telegram_link_codes).where(
                    models.telegram_link_codes.c.code_hash == TokenService.sha256(code),
                    models.telegram_link_codes.c.used_at.is_(None),
                    models.telegram_link_codes.c.expires_at > utc_now(),
                )
            ).mappings().first()
            if row:
                tenant = self.db.execute(
                    select(models.tenants.c.razon_social).where(models.tenants.c.id == row["tenant_id"])
                ).scalar_one_or_none()
                now = utc_now()
                self.db.execute(
                    sqlite_insert(models.telegram_customer_links)
                    .values(
                        tenant_id=row["tenant_id"],
                        customer_id=row["customer_id"],
                        chat_id=chat_id,
                        telegram_username=message.get("from", {}).get("username"),
                        status="LINKED",
                        linked_at=now,
                        created_at=now,
                        updated_at=now,
                    )
                    .on_conflict_do_update(
                        index_elements=["tenant_id", "customer_id"],
                        set_={
                            "chat_id": chat_id,
                            "status": "LINKED",
                            "linked_at": now,
                            "blocked_at": None,
                            "updated_at": now,
                        },
                    )
                )
                self.db.execute(
                    update(models.telegram_link_codes)
                    .where(models.telegram_link_codes.c.id == row["id"])
                    .values(used_at=now)
                )
                self.port.send_message(chat_id, f"Vinculado con {tenant or 'Cotización Express'}.")
            else:
                self.port.send_message(chat_id, "No fue posible vincular la cuenta. Solicite un nuevo enlace.")
            self.db.commit()
            return {"ok": True}

        callback = payload.get("callback_query") or {}
        data = callback.get("data", "")
        self.port.answer_callback(callback.get("id", ""), "Registrando respuesta…")
        parts = data.split(":")
        if len(parts) == 3 and parts[0] == "ce":
            delivery = self.db.execute(
                select(models.telegram_deliveries).where(models.telegram_deliveries.c.short_code == parts[2])
            ).mappings().first()
            if delivery and str(delivery["chat_id"]) == chat_id:
                response_type = {"ok": "ACEPTAR", "no": "RECHAZAR", "aj": "AJUSTAR"}.get(parts[1])
                if response_type:
                    PublicQuoteService(self.db).respond(
                        token=None,
                        response_type=response_type,
                        note=None,
                        occurred_at=utc_now(),
                        channel="TELEGRAM",
                        idempotency_key=f"tg:{callback.get('id', '')}",
                        quote_id=delivery["quote_version_id"],
                        tenant_id=delivery["tenant_id"],
                    )
        self.db.commit()
        return {"ok": True}
