import base64
import binascii
import json
from datetime import datetime, timedelta, timezone
from io import BytesIO
from typing import Any

from PIL import Image
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.application.audit_service import AuditService
from app.application.tenant_context import TenantContext
from app.domain.errors import ConflictError, ForbiddenError, NotFoundError, ValidationError
from app.domain.token import TokenService
from app.infrastructure.db import models
from app.infrastructure.db.repositories import AuditRepository
from app.infrastructure.db.session import utc_now
from app.infrastructure.security.password_hasher import PasswordHasher
from app.settings import Settings

_ALLOWED_MIME = {"image/png", "image/jpeg"}


def decode_logo(logo: str) -> tuple[bytes, str]:
    try:
        raw = base64.b64decode(logo, validate=True)
    except (binascii.Error, ValueError):
        raise ValidationError("Logo base64 inválido", field="logo", code="INVALID_LOGO") from None
    if len(raw) > 2 * 1024 * 1024:
        raise ValidationError("Logo mayor a 2 MB", field="logo", code="LOGO_TOO_LARGE")
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        mime = "image/png"
    elif raw.startswith(b"\xff\xd8\xff"):
        mime = "image/jpeg"
    else:
        raise ValidationError("Logo debe ser PNG o JPG", field="logo", code="INVALID_LOGO_TYPE")
    try:
        with Image.open(BytesIO(raw)) as image:
            if max(image.size) > 2000:
                raise ValidationError("Logo mayor a 2000 px", field="logo", code="LOGO_TOO_LARGE")
    except ValidationError:
        raise
    except Exception:
        raise ValidationError("Logo inválido", field="logo", code="INVALID_LOGO") from None
    return raw, mime


class TenantService:
    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.hasher = PasswordHasher()

    def _insert_tenant_and_admin(
        self,
        *,
        razon_social: str,
        nit: str,
        email_contacto: str,
        telefono_contacto: str | None,
        direccion: str | None,
        contacto_nombre: str | None,
        admin_email: str,
        admin_full_name: str,
        initial_password: str,
        must_change_password: bool = True,
    ) -> dict:
        tenant_id = TokenService.uuid4()
        admin_id = TokenService.uuid4()
        now = utc_now()
        self.db.execute(
            models.tenants.insert().values(
                id=tenant_id,
                razon_social=razon_social,
                nit=nit,
                email_contacto=email_contacto,
                telefono_contacto=telefono_contacto,
                direccion=direccion,
                contacto_nombre=contacto_nombre,
                activo=1,
                created_at=now,
                updated_at=now,
            )
        )
        self.db.execute(
            models.tenant_settings.insert().values(
                tenant_id=tenant_id,
                primary_color="#2563EB",
                days_valid=15,
                quote_prefix="COT",
                order_prefix="PED",
                conditions="",
                currency="COP",
                timezone="America/Bogota",
                conversion_enabled=1,
            )
        )
        self.db.execute(
            models.users.insert().values(
                id=admin_id,
                tenant_id=tenant_id,
                email=admin_email.lower(),
                password_hash=self.hasher.hash(initial_password),
                must_change_password=int(must_change_password),
                full_name=admin_full_name,
                role="BUSINESS_ADMIN",
                state="ACTIVE",
                created_at=now,
                updated_at=now,
            )
        )
        return {"tenant_id": tenant_id, "admin_user_id": admin_id, "password": initial_password}

    def create_tenant(self, payload: Any) -> dict:
        result = self._insert_tenant_and_admin(
            razon_social=payload.razon_social,
            nit=payload.nit,
            email_contacto=payload.email_contacto,
            telefono_contacto=payload.telefono_contacto,
            direccion=payload.direccion,
            contacto_nombre=payload.contacto_nombre,
            admin_email=payload.admin.email,
            admin_full_name=payload.admin.full_name,
            initial_password=TokenService.opaque(12),
        )
        self.db.commit()
        return result

    def create_telegram_tenant(
        self,
        *,
        chat_id: str,
        razon_social: str,
        nit: str,
        email_contacto: str,
        telefono_contacto: str | None,
        direccion: str | None,
        contacto_nombre: str,
        admin_email: str,
        admin_full_name: str,
    ) -> dict:
        linked_user = self.db.execute(
            select(models.telegram_user_links.c.user_id).where(
                models.telegram_user_links.c.chat_id == chat_id
            )
        ).first()
        linked_customer = self.db.execute(
            select(models.telegram_customer_links.c.customer_id).where(
                models.telegram_customer_links.c.chat_id == chat_id
            )
        ).first()
        if linked_user or linked_customer:
            raise ForbiddenError("Esta cuenta de Telegram ya está asociada a un usuario o cliente")

        normalized_email = admin_email.strip().lower()
        if self.db.execute(
            select(models.tenants.c.id).where(models.tenants.c.nit == nit)
        ).scalar_one_or_none():
            raise ConflictError("La identificación del negocio ya está registrada")
        if self.db.execute(
            select(models.users.c.id).where(models.users.c.email == normalized_email)
        ).scalar_one_or_none():
            raise ConflictError("El correo del administrador ya está registrado")

        initial_password = TokenService.opaque(12)
        try:
            result = self._insert_tenant_and_admin(
                razon_social=razon_social,
                nit=nit,
                email_contacto=email_contacto,
                telefono_contacto=telefono_contacto,
                direccion=direccion,
                contacto_nombre=contacto_nombre,
                admin_email=normalized_email,
                admin_full_name=admin_full_name,
                initial_password=initial_password,
                must_change_password=False,
            )
            now = utc_now()
            self.db.execute(
                models.telegram_user_links.insert().values(
                    tenant_id=result["tenant_id"],
                    user_id=result["admin_user_id"],
                    chat_id=chat_id,
                    status="LINKED",
                    linked_at=now,
                    created_at=now,
                    updated_at=now,
                )
            )
            reset_token = TokenService.opaque(24)
            reset_expires = (
                datetime.now(timezone.utc) + timedelta(minutes=30)
            ).isoformat().replace("+00:00", "Z")
            self.db.execute(
                models.password_reset_tokens.insert().values(
                    id=TokenService.uuid4(),
                    user_id=result["admin_user_id"],
                    token_hash=TokenService.sha256(reset_token),
                    expires_at=reset_expires,
                    used_at=None,
                    issued_by=None,
                    created_at=now,
                )
            )
            context = TenantContext(
                result["tenant_id"],
                result["admin_user_id"],
                "BUSINESS_ADMIN",
                "telegram-business-registration",
            )
            AuditService(AuditRepository(self.db), context.correlation_id).record(
                context,
                "TENANT_CREATED",
                "tenant",
                result["tenant_id"],
                after={"razon_social": razon_social, "nit": nit, "admin_email": normalized_email},
            )
            self.db.commit()
        except IntegrityError as error:
            self.db.rollback()
            raise ConflictError(
                "No fue posible registrar el negocio: el correo, la identificación o la cuenta de Telegram ya están en uso"
            ) from error
        result.pop("password")
        result["password_setup_url"] = (
            f"{self.settings.public_base_url.rstrip('/')}/recuperar?token={reset_token}"
        )
        return result

    def set_state(self, tenant_id: str, active: bool, correlation_id: str) -> None:
        now = utc_now()
        self.db.execute(
            update(models.tenants).where(models.tenants.c.id == tenant_id).values(activo=int(active), updated_at=now)
        )
        if not active:
            user_ids = select(models.users.c.id).where(models.users.c.tenant_id == tenant_id)
            self.db.execute(
                update(models.sessions)
                .where(models.sessions.c.user_id.in_(user_ids), models.sessions.c.revoked_at.is_(None))
                .values(revoked_at=now)
            )
        context = TenantContext(tenant_id, "SYSTEM", "PLATFORM_ADMIN", correlation_id)
        AuditService(AuditRepository(self.db), correlation_id).record(
            context, "TENANT_STATE_CHANGED", "tenant", tenant_id, after={"active": active}
        )
        self.db.commit()

    def get_settings(self, tenant_id: str) -> dict:
        tenant = self.db.execute(select(models.tenants).where(models.tenants.c.id == tenant_id)).mappings().first()
        config = self.db.execute(
            select(models.tenant_settings).where(models.tenant_settings.c.tenant_id == tenant_id)
        ).mappings().first()
        if not tenant or not config:
            raise NotFoundError("Configuración no encontrada")
        template = self.db.execute(
            select(models.quote_template.c.template_key).where(
                models.quote_template.c.tenant_id == tenant_id,
                models.quote_template.c.is_active == 1,
            )
        ).scalar_one_or_none()
        return {
            "razon_social": tenant["razon_social"],
            "nit": tenant["nit"],
            "email_contacto": tenant["email_contacto"],
            "telefono_contacto": tenant["telefono_contacto"],
            "direccion": tenant["direccion"],
            "contacto_nombre": tenant["contacto_nombre"],
            "logo_mime": config["logo_mime"],
            "primary_color": config["primary_color"],
            "days_valid": config["days_valid"],
            "quote_prefix": config["quote_prefix"],
            "order_prefix": config["order_prefix"],
            "conditions": config["conditions"],
            "currency": config["currency"],
            "timezone": config["timezone"],
            "conversion_enabled": bool(config["conversion_enabled"]),
            "pricing_rules_json": config.get("pricing_rules_json", "{}"),
            "pricing_rules_version": config.get("pricing_rules_version", "v1"),
            "default_template_key": template or "default",
            "discount_presets": json.loads(config["discount_presets_json"]),
        }

    def update_settings(self, context: TenantContext, payload: Any) -> dict:
        values = payload.model_dump(exclude_unset=True)
        logo = values.pop("logo", None)
        remove_logo = values.pop("remove_logo", False)
        values.pop("identificacion", None)
        if remove_logo and logo is not None:
            raise ValidationError("No se puede cargar y eliminar el logo en la misma operación")
        if "days_valid" in values and not 1 <= values["days_valid"] <= 90:
            raise ValidationError("days_valid debe estar entre 1 y 90")
        template_key = values.pop("default_template_key", None)
        discount_presets = values.pop("discount_presets", None)
        if discount_presets is not None:
            values["discount_presets_json"] = json.dumps(discount_presets)
        tenant_updates = {key: values.pop(key) for key in ("razon_social", "email_contacto", "telefono_contacto", "direccion", "contacto_nombre") if key in values}
        if "identificacion" in payload.model_fields_set:
            tenant_updates["nit"] = payload.identificacion
        if tenant_updates:
            self.db.execute(
                update(models.tenants).where(models.tenants.c.id == context.tenant_id).values(**tenant_updates)
            )
        if remove_logo:
            values["logo_blob"] = None
            values["logo_mime"] = None
        elif logo is not None:
            blob, mime = decode_logo(logo)
            values["logo_blob"] = blob
            values["logo_mime"] = mime
        if values:
            self.db.execute(
                update(models.tenant_settings)
                .where(models.tenant_settings.c.tenant_id == context.tenant_id)
                .values(**values)
            )
        if template_key:
            now = utc_now()
            self.db.execute(
                update(models.quote_template)
                .where(models.quote_template.c.tenant_id == context.tenant_id)
                .values(is_active=0, updated_at=now)
            )
            self.db.execute(
                models.quote_template.insert().prefix_with("OR REPLACE").values(
                    tenant_id=context.tenant_id,
                    template_key=template_key,
                    name=template_key,
                    config_json="{}",
                    is_active=1,
                    created_at=now,
                    updated_at=now,
                )
            )
        audit_values = {key: value for key, value in values.items() if key != "logo_blob"}
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context,
            "TENANT_SETTINGS_UPDATED",
            "tenant_settings",
            context.tenant_id,
            after={**audit_values, "default_template_key": template_key},
        )
        self.db.commit()
        return self.get_settings(context.tenant_id)

    def list_users(self, tenant_id: str) -> list[dict]:
        rows = self.db.execute(
            select(models.users).where(models.users.c.tenant_id == tenant_id, models.users.c.deleted_at.is_(None))
        ).mappings().all()
        return [dict(row) for row in rows]

    def create_user(self, context: TenantContext, payload: Any) -> dict:
        existing = self.db.execute(
            select(models.users.c.id).where(models.users.c.email == payload.email.lower())
        ).scalar_one_or_none()
        if existing:
            raise ConflictError("El email ya está registrado")
        user_id = TokenService.uuid4()
        now = utc_now()
        self.db.execute(
            models.users.insert().values(
                id=user_id,
                tenant_id=context.tenant_id,
                email=payload.email.lower(),
                password_hash=self.hasher.hash(payload.password),
                full_name=payload.full_name,
                role=payload.role,
                state="ACTIVE",
                created_at=now,
                updated_at=now,
            )
        )
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context, "USER_CREATED", "user", user_id, after={"email": payload.email.lower(), "role": payload.role}
        )
        self.db.commit()
        return {"id": user_id, "email": payload.email.lower(), "full_name": payload.full_name, "role": payload.role, "state": "ACTIVE"}

    def update_user(self, context: TenantContext, user_id: str, payload: Any) -> dict:
        user = self.db.execute(
            select(models.users).where(models.users.c.id == user_id, models.users.c.tenant_id == context.tenant_id)
        ).mappings().first()
        if not user:
            raise NotFoundError("Usuario no encontrado")
        if payload.role == "PLATFORM_ADMIN":
            raise ForbiddenError("No se puede asignar PLATFORM_ADMIN")
        values = payload.model_dump(exclude_unset=True)
        self.db.execute(
            update(models.users).where(models.users.c.id == user_id).values(**values, updated_at=utc_now())
        )
        self.db.commit()
        return {**dict(user), **values}

    def issue_reset_token(self, context: TenantContext, user_id: str, public_base_url: str) -> dict:
        user = self.db.execute(
            select(models.users).where(models.users.c.id == user_id, models.users.c.tenant_id == context.tenant_id)
        ).mappings().first()
        if not user or user["state"] != "ACTIVE":
            raise NotFoundError("Usuario no encontrado o inactivo")
        from datetime import datetime, timedelta, timezone

        token = TokenService.opaque(24)
        expires = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat().replace("+00:00", "Z")
        self.db.execute(
            models.password_reset_tokens.insert().values(
                id=TokenService.uuid4(),
                user_id=user_id,
                token_hash=TokenService.sha256(token),
                expires_at=expires,
                issued_by=context.user_id,
                created_at=utc_now(),
            )
        )
        self.db.commit()
        return {"reset_url": f"{public_base_url.rstrip('/')}/recuperar?token={token}"}

    def reset_password(self, token: str, new_password: str) -> None:
        row = self.db.execute(
            select(models.password_reset_tokens).where(
                models.password_reset_tokens.c.token_hash == TokenService.sha256(token),
                models.password_reset_tokens.c.used_at.is_(None),
                models.password_reset_tokens.c.expires_at > utc_now(),
            )
        ).mappings().first()
        if not row:
            raise NotFoundError("Enlace inválido o vencido")
        now = utc_now()
        self.db.execute(
            update(models.users)
            .where(models.users.c.id == row["user_id"])
            .values(
                password_hash=self.hasher.hash(new_password),
                must_change_password=0,
                updated_at=now,
            )
        )
        self.db.execute(
            update(models.password_reset_tokens)
            .where(models.password_reset_tokens.c.id == row["id"])
            .values(used_at=now)
        )
        self.db.execute(
            update(models.sessions)
            .where(models.sessions.c.user_id == row["user_id"], models.sessions.c.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        self.db.commit()
