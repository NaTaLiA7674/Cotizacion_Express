from datetime import datetime, timezone

from sqlalchemy import (
    CheckConstraint,
    Column,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    LargeBinary,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
    and_,
    text,
)

metadata = MetaData()

TEXT = String
NUMERIC = Integer
UUID = String(36)
ISO = String(40)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def audit_columns(tenant: bool = True, mutable: bool = True, created_by_nullable: bool = True) -> list[Column]:
    columns: list[Column] = []
    if tenant:
        columns.append(Column("tenant_id", UUID, primary_key=True, index=True))
    columns.append(Column("created_at", ISO, nullable=False, default=_now))
    columns.append(Column("created_by", UUID, nullable=created_by_nullable))
    if mutable:
        columns.append(Column("updated_at", ISO, nullable=False, default=_now))
        columns.append(Column("updated_by", UUID, nullable=True))
        columns.append(Column("deleted_at", ISO, nullable=True))
    return columns


tenants = Table(
    "tenants",
    metadata,
    Column("id", UUID, primary_key=True),
    Column("razon_social", TEXT, nullable=False),
    Column("nit", TEXT, nullable=False),
    Column("email_contacto", TEXT, nullable=False),
    Column("telefono_contacto", TEXT, nullable=True),
    Column("direccion", TEXT, nullable=True),
    Column("contacto_nombre", TEXT, nullable=True),
    Column("activo", NUMERIC, nullable=False, default=text("1")),
    Column("created_at", ISO, nullable=False, default=_now),
    Column("updated_at", ISO, nullable=False, default=_now),
    UniqueConstraint("nit", name="uq_tenants_nit"),
)

users = Table(
    "users",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(tenant=False),
    Column("tenant_id", UUID, nullable=True, index=True),
    Column("email", TEXT, nullable=False),
    Column("password_hash", TEXT, nullable=False),
    Column("must_change_password", NUMERIC, nullable=False, default=text("0"), server_default=text("0")),
    Column("full_name", TEXT, nullable=False),
    Column("role", TEXT, nullable=False),
    Column("state", TEXT, nullable=False, default="ACTIVE"),
    ForeignKeyConstraint(["tenant_id"], ["tenants.id"]),
    UniqueConstraint("tenant_id", "id", name="uq_users_tenant_id"),
    UniqueConstraint("email", name="uq_users_email"),
    CheckConstraint("role IN ('PLATFORM_ADMIN','BUSINESS_ADMIN','SELLER')", name="ck_users_role"),
    CheckConstraint("state IN ('ACTIVE','INACTIVE')", name="ck_users_state"),
)

sessions = Table(
    "sessions",
    metadata,
    Column("id", UUID, primary_key=True),
    Column("user_id", UUID, nullable=False),
    Column("token_hash", TEXT, nullable=False, unique=True),
    Column("csrf_token_hash", TEXT, nullable=False),
    Column("expires_at", ISO, nullable=False),
    Column("revoked_at", ISO, nullable=True),
    Column("created_at", ISO, nullable=False, default=_now),
    ForeignKeyConstraint(["user_id"], ["users.id"]),
)

password_reset_tokens = Table(
    "password_reset_tokens",
    metadata,
    Column("id", UUID, primary_key=True),
    Column("user_id", UUID, nullable=False),
    Column("token_hash", TEXT, nullable=False, unique=True),
    Column("expires_at", ISO, nullable=False),
    Column("used_at", ISO, nullable=True),
    Column("issued_by", UUID, nullable=True),
    Column("created_at", ISO, nullable=False, default=_now),
    ForeignKeyConstraint(["user_id"], ["users.id"]),
    ForeignKeyConstraint(["issued_by"], ["users.id"]),
)

idempotency_records = Table(
    "idempotency_records",
    metadata,
    Column("scope", TEXT, primary_key=True),
    Column("idempotency_key", TEXT, primary_key=True),
    Column("endpoint", TEXT, nullable=False),
    Column("request_hash", TEXT, nullable=False),
    Column("status_code", TEXT, nullable=False),
    Column("response_json", TEXT, nullable=False),
    Column("created_at", ISO, nullable=False, default=_now),
    Column("expires_at", ISO, nullable=False),
)

login_attempts = Table(
    "login_attempts",
    metadata,
    Column("email_hash", TEXT, primary_key=True),
    Column("ip_bucket", TEXT, primary_key=True),
    Column("window_start", TEXT, primary_key=True),
    Column("attempt_count", NUMERIC, nullable=False, default=text("0")),
    Column("blocked_until", ISO, nullable=True),
)

tenant_settings = Table(
    "tenant_settings",
    metadata,
    Column("tenant_id", UUID, primary_key=True),
    Column("logo_blob", LargeBinary, nullable=True),
    Column("logo_mime", TEXT, nullable=True),
    Column("primary_color", TEXT, nullable=False, default="#2563EB"),
    Column("days_valid", NUMERIC, nullable=False, default=text("15")),
    Column("quote_prefix", TEXT, nullable=False, default="COT"),
    Column("order_prefix", TEXT, nullable=False, default="PED"),
    Column("conditions", TEXT, nullable=False, default=""),
    Column("currency", TEXT, nullable=False, default="COP"),
    Column("timezone", TEXT, nullable=False, default="America/Bogota"),
    Column("conversion_enabled", NUMERIC, nullable=False, default=text("1")),
    Column("pricing_rules_json", Text, nullable=False, default="{}"),
    Column("pricing_rules_version", String(20), nullable=False, default="v1"),
    Column("discount_presets_json", Text, nullable=False, default="[]"),
    ForeignKeyConstraint(["tenant_id"], ["tenants.id"]),
)

customers = Table(
    "customers",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(),
    Column("nombre", TEXT, nullable=False),
    Column("customer_type", TEXT, nullable=False, default="PERSONA"),
    Column("nit", TEXT, nullable=True),
    Column("identification_normalized", TEXT, nullable=True),
    Column("email", TEXT, nullable=True),
    Column("telefono", TEXT, nullable=True),
    Column("direccion", TEXT, nullable=True),
)

Index(
    "uq_customers_identification",
    customers.c.tenant_id,
    customers.c.identification_normalized,
    unique=True,
    sqlite_where=and_(customers.c.identification_normalized.isnot(None), customers.c.deleted_at.is_(None)),
)

categories = Table(
    "categories",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(mutable=False),
    Column("deleted_at", ISO, nullable=True),
    Column("name", TEXT, nullable=False),
    Column("position", NUMERIC, nullable=False, default=text("0")),
    UniqueConstraint("tenant_id", "name", name="uq_categories_name"),
)

taxes = Table(
    "taxes",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(mutable=False),
    Column("deleted_at", ISO, nullable=True),
    Column("name", TEXT, nullable=False),
    Column("rate_bp", NUMERIC, nullable=False),
    Column("active", NUMERIC, nullable=False, default=text("1")),
)

catalog_items = Table(
    "catalog_items",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(),
    Column("category_id", UUID, nullable=True),
    Column("sku", TEXT, nullable=False),
    Column("name", TEXT, nullable=False),
    Column("description", Text, nullable=False, default=""),
    Column("reference", TEXT, nullable=True),
    Column("unit", TEXT, nullable=False, default="unidad"),
    Column("unit_price_cents", NUMERIC, nullable=False, default=text("0")),
    Column("default_tax_id", UUID, nullable=True),
    Column("active", NUMERIC, nullable=False, default=text("1")),
    Column("version", NUMERIC, nullable=False, default=text("1")),
    ForeignKeyConstraint(["tenant_id", "category_id"], ["categories.tenant_id", "categories.id"]),
    ForeignKeyConstraint(["tenant_id", "default_tax_id"], ["taxes.tenant_id", "taxes.id"]),
    UniqueConstraint("tenant_id", "sku", name="uq_catalog_items_sku"),
)

numbering_sequences = Table(
    "numbering_sequences",
    metadata,
    Column("tenant_id", UUID, primary_key=True),
    Column("year", NUMERIC, primary_key=True),
    Column("kind", TEXT, primary_key=True),
    Column("next_value", NUMERIC, nullable=False, default=text("1")),
    Column("updated_at", ISO, nullable=False, default=_now),
)

quote_bases = Table(
    "quote_bases",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(),
    Column("base_number", NUMERIC, nullable=True),
    Column("year", TEXT, nullable=True),
    Column("current_version_id", UUID, nullable=True),
    UniqueConstraint("tenant_id", "year", "base_number", name="uq_quote_bases_number"),
)

quote_versions = Table(
    "quote_versions",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(),
    Column("base_id", UUID, nullable=False),
    Column("version_number", NUMERIC, nullable=False),
    Column("previous_version_id", UUID, nullable=True),
    Column("status", TEXT, nullable=False, default="BORRADOR"),
    Column("customer_id", UUID, nullable=False),
    Column("seller_id", UUID, nullable=False),
    Column("issue_date", ISO, nullable=True),
    Column("share_date", ISO, nullable=True),
    Column("valid_until", ISO, nullable=True),
    Column("global_discount_bp", NUMERIC, nullable=False, default=text("0")),
    Column("conditions", TEXT, nullable=False, default=""),
    Column("notes", TEXT, nullable=False, default=""),
    Column("first_viewed_at", ISO, nullable=True),
    Column("last_viewed_at", ISO, nullable=True),
    Column("view_count", NUMERIC, nullable=False, default=text("0")),
    Column("total_cents", NUMERIC, nullable=False, default=text("0")),
    Column("version", NUMERIC, nullable=False, default=text("1")),
    Column("template_key", String(80), nullable=False, default="default"),
    ForeignKeyConstraint(["tenant_id", "base_id"], ["quote_bases.tenant_id", "quote_bases.id"]),
    ForeignKeyConstraint(["tenant_id", "customer_id"], ["customers.tenant_id", "customers.id"]),
    ForeignKeyConstraint(["tenant_id", "seller_id"], ["users.tenant_id", "users.id"]),
    UniqueConstraint("tenant_id", "base_id", "version_number", name="uq_quote_versions_version"),
    Index("ix_quotes_seller_status", "tenant_id", "seller_id", "status", "created_at"),
    Index("ix_quotes_valid_until", "tenant_id", "status", "valid_until"),
)

quote_snapshots = Table(
    "quote_snapshots",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(mutable=False),
    Column("quote_version_id", UUID, nullable=False, unique=True),
    Column("payload_json", TEXT, nullable=False),
    Column("payload_sha256", TEXT, nullable=False),
    ForeignKeyConstraint(["tenant_id", "quote_version_id"], ["quote_versions.tenant_id", "quote_versions.id"]),
)

quote_lines = Table(
    "quote_lines",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(mutable=False),
    Column("quote_version_id", UUID, nullable=False),
    Column("catalog_item_id", UUID, nullable=True),
    Column("description", TEXT, nullable=False),
    Column("unit", TEXT, nullable=False, default="unidad"),
    Column("quantity", NUMERIC, nullable=False),
    Column("unit_price_cents", NUMERIC, nullable=False),
    Column("discount_type", TEXT, nullable=False, default="PERCENT"),
    Column("discount_value", NUMERIC, nullable=False, default=text("0")),
    Column("tax_rate_bp", NUMERIC, nullable=False, default=text("0")),
    Column("line_base_cents", NUMERIC, nullable=False, default=text("0")),
    Column("line_discount_cents", NUMERIC, nullable=False, default=text("0")),
    Column("line_tax_cents", NUMERIC, nullable=False, default=text("0")),
    Column("line_total_cents", NUMERIC, nullable=False, default=text("0")),
    Column("position", TEXT, nullable=False),
    ForeignKeyConstraint(["tenant_id", "quote_version_id"], ["quote_versions.tenant_id", "quote_versions.id"]),
    Index("ix_quote_lines_position", "tenant_id", "quote_version_id", "position"),
)

quote_additionals = Table(
    "quote_additionals",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(mutable=False),
    Column("quote_version_id", UUID, nullable=False),
    Column("kind", TEXT, nullable=False, default="OTRO"),
    Column("description", TEXT, nullable=False),
    Column("unit", TEXT, nullable=False, default="unidad"),
    Column("amount_cents", NUMERIC, nullable=False),
    Column("taxable", NUMERIC, nullable=False, default=text("0")),
    Column("tax_rate_bp", NUMERIC, nullable=False, default=text("0")),
    Column("line_base_cents", NUMERIC, nullable=False, default=text("0")),
    Column("line_discount_cents", NUMERIC, nullable=False, default=text("0")),
    Column("line_tax_cents", NUMERIC, nullable=False, default=text("0")),
    Column("line_total_cents", NUMERIC, nullable=False, default=text("0")),
    Column("position", TEXT, nullable=False),
    ForeignKeyConstraint(["tenant_id", "quote_version_id"], ["quote_versions.tenant_id", "quote_versions.id"]),
    Index("ix_quote_additionals_position", "tenant_id", "quote_version_id", "position"),
)

quote_documents = Table(
    "quote_documents",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(mutable=False),
    Column("quote_version_id", UUID, nullable=False, unique=True),
    Column("quote_number", TEXT, nullable=False),
    Column("pdf_blob", LargeBinary, nullable=False),
    Column("pdf_sha256", TEXT, nullable=False),
    Column("size_bytes", TEXT, nullable=False),
    Column("generated_at", ISO, nullable=False, default=_now),
    Column("template_version", TEXT, nullable=False, default="v1"),
    ForeignKeyConstraint(["tenant_id", "quote_version_id"], ["quote_versions.tenant_id", "quote_versions.id"]),
    Index("ix_quote_documents_number", "tenant_id", "quote_number"),
)

public_tokens = Table(
    "public_tokens",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(mutable=False),
    Column("quote_version_id", UUID, nullable=False),
    Column("token_hash", TEXT, nullable=False, unique=True),
    Column("token_prefix", TEXT, nullable=False),
    Column("state", TEXT, nullable=False, default="DISABLED"),
    Column("enabled_at", ISO, nullable=True),
    Column("rotated_at", ISO, nullable=True),
    Column("rotation_reason", TEXT, nullable=True),
    Column("expires_at_read", ISO, nullable=False),
    Column("expires_at_action", ISO, nullable=False),
    Column("revoked_at", ISO, nullable=True),
    Column("last_used_at", ISO, nullable=True),
    ForeignKeyConstraint(["tenant_id", "quote_version_id"], ["quote_versions.tenant_id", "quote_versions.id"]),
    Index("ix_public_tokens_version", "tenant_id", "quote_version_id"),
)

Index(
    "uq_public_tokens_enabled",
    public_tokens.c.tenant_id,
    public_tokens.c.quote_version_id,
    unique=True,
    sqlite_where=and_(public_tokens.c.state == "ENABLED", public_tokens.c.revoked_at.is_(None)),
)

public_token_attempts = Table(
    "public_token_attempts",
    metadata,
    Column("token_prefix", TEXT, primary_key=True),
    Column("ip_bucket", TEXT, primary_key=True),
    Column("window_start", TEXT, primary_key=True),
    Column("read_count", NUMERIC, nullable=False, default=text("0")),
    Column("response_count", NUMERIC, nullable=False, default=text("0")),
)

sharing_records = Table(
    "sharing_records",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(mutable=False),
    Column("quote_version_id", UUID, nullable=False),
    Column("actor_id", UUID, nullable=False),
    Column("channel", TEXT, nullable=False),
    Column("recipient", TEXT, nullable=True),
    Column("note", TEXT, nullable=True),
    Column("shared_at", ISO, nullable=False, default=_now),
    Column("provider_verified", NUMERIC, nullable=False, default=text("0")),
    Column("message_id", TEXT, nullable=True),
    Column("replacement_skipped_reason", TEXT, nullable=True),
    ForeignKeyConstraint(["tenant_id", "quote_version_id"], ["quote_versions.tenant_id", "quote_versions.id"]),
    CheckConstraint("channel IN ('MANUAL','WHATSAPP','OTRO','TELEGRAM')", name="ck_sharing_channel"),
)

view_events = Table(
    "view_events",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(mutable=False),
    Column("quote_version_id", UUID, nullable=False),
    Column("occurred_at", ISO, nullable=False, default=_now),
    Column("qualified", TEXT, nullable=False),
    Column("reason", TEXT, nullable=True),
    ForeignKeyConstraint(["tenant_id", "quote_version_id"], ["quote_versions.tenant_id", "quote_versions.id"]),
)

responses = Table(
    "responses",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(mutable=False),
    Column("quote_version_id", UUID, nullable=False),
    Column("public_token_id", UUID, nullable=True),
    Column("actor_id", UUID, nullable=True),
    Column("type", TEXT, nullable=False),
    Column("source", TEXT, nullable=False),
    Column("channel", TEXT, nullable=False),
    Column("note", TEXT, nullable=True),
    Column("occurred_at", ISO, nullable=False, default=_now),
    Column("idempotency_key", TEXT, nullable=False, unique=True),
    ForeignKeyConstraint(["tenant_id", "quote_version_id"], ["quote_versions.tenant_id", "quote_versions.id"]),
    CheckConstraint("type IN ('ACEPTAR','RECHAZAR','AJUSTAR')", name="ck_responses_type"),
)

state_events = Table(
    "state_events",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(mutable=False),
    Column("quote_version_id", UUID, nullable=False),
    Column("from_state", TEXT, nullable=True),
    Column("to_state", TEXT, nullable=False),
    Column("actor_type", TEXT, nullable=False),
    Column("actor_id", UUID, nullable=True),
    Column("reason", TEXT, nullable=True),
    Column("occurred_at", ISO, nullable=False, default=_now),
    Column("correlation_id", TEXT, nullable=False),
    ForeignKeyConstraint(["tenant_id", "quote_version_id"], ["quote_versions.tenant_id", "quote_versions.id"]),
)

orders = Table(
    "orders",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(),
    Column("order_number", TEXT, nullable=False),
    Column("quote_version_id", UUID, nullable=False, unique=True),
    Column("state", TEXT, nullable=False, default="PENDIENTE"),
    Column("legacy_state", String(40), nullable=True),
    Column("cancellation_reason", TEXT, nullable=True),
    Column("version", NUMERIC, nullable=False, default=text("1")),
    Column("total_cents", NUMERIC, nullable=False),
    Column("snapshot_json", TEXT, nullable=False),
    ForeignKeyConstraint(["tenant_id", "quote_version_id"], ["quote_versions.tenant_id", "quote_versions.id"]),
)

order_events = Table(
    "order_events",
    metadata,
    Column("id", UUID, primary_key=True),
    *audit_columns(mutable=False),
    Column("order_id", UUID, nullable=False),
    Column("from_state", TEXT, nullable=True),
    Column("to_state", TEXT, nullable=False),
    Column("actor_id", UUID, nullable=False),
    Column("reason", TEXT, nullable=True),
    Column("occurred_at", ISO, nullable=False, default=_now),
    ForeignKeyConstraint(["tenant_id", "order_id"], ["orders.tenant_id", "orders.id"]),
)

audit_logs = Table(
    "audit_logs",
    metadata,
    Column("id", UUID, primary_key=True),
    Column("tenant_id", UUID, index=True),
    Column("actor_id", UUID, nullable=True),
    Column("actor_type", TEXT, nullable=False),
    Column("action", TEXT, nullable=False),
    Column("entity_type", TEXT, nullable=False),
    Column("entity_id", TEXT, nullable=False),
    Column("before_json", TEXT, nullable=True),
    Column("after_json", TEXT, nullable=True),
    Column("correlation_id", TEXT, nullable=False),
    Column("occurred_at", ISO, nullable=False, default=_now),
    Index("ix_audit_entity", "tenant_id", "entity_type", "entity_id", "occurred_at"),
)

telegram_customer_links = Table(
    "telegram_customer_links",
    metadata,
    Column("tenant_id", UUID, primary_key=True),
    Column("customer_id", UUID, primary_key=True),
    Column("chat_id", TEXT, nullable=False),
    Column("telegram_username", TEXT, nullable=True),
    Column("status", TEXT, nullable=False, default="PENDING"),
    Column("linked_at", ISO, nullable=True),
    Column("blocked_at", ISO, nullable=True),
    Column("created_at", ISO, nullable=False, default=_now),
    Column("updated_at", ISO, nullable=False, default=_now),
    ForeignKeyConstraint(["tenant_id", "customer_id"], ["customers.tenant_id", "customers.id"]),
    CheckConstraint("status IN ('NONE','PENDING','LINKED','BLOCKED')", name="ck_tg_link_status"),
)

telegram_link_codes = Table(
    "telegram_link_codes",
    metadata,
    Column("id", UUID, primary_key=True),
    Column("tenant_id", UUID, nullable=False, index=True),
    Column("customer_id", UUID, nullable=False),
    Column("code_hash", TEXT, nullable=False, unique=True),
    Column("expires_at", ISO, nullable=False),
    Column("used_at", ISO, nullable=True),
    Column("created_by", UUID, nullable=False),
    Column("created_at", ISO, nullable=False, default=_now),
    ForeignKeyConstraint(["tenant_id", "customer_id"], ["customers.tenant_id", "customers.id"]),
    Index("ix_tg_codes_customer", "tenant_id", "customer_id"),
)

telegram_deliveries = Table(
    "telegram_deliveries",
    metadata,
    Column("id", UUID, primary_key=True),
    Column("tenant_id", UUID, nullable=False, index=True),
    Column("quote_id", UUID, nullable=False),
    Column("quote_version_id", UUID, nullable=False),
    Column("customer_id", UUID, nullable=False),
    Column("chat_id", TEXT, nullable=False),
    Column("short_code", TEXT, nullable=False, unique=True),
    Column("document_message_id", TEXT, nullable=True),
    Column("status", TEXT, nullable=False, default="PENDING"),
    Column("created_at", ISO, nullable=False, default=_now),
    ForeignKeyConstraint(["tenant_id", "quote_version_id"], ["quote_versions.tenant_id", "quote_versions.id"]),
)

telegram_pending_inputs = Table(
    "telegram_pending_inputs",
    metadata,
    Column("chat_id", TEXT, primary_key=True),
    Column("delivery_id", UUID, nullable=True),
    Column("action", TEXT, nullable=False),
    Column("flow", String(40), nullable=False, default="RESPONSE"),
    Column("step", String(40), nullable=False, default="CHOICE"),
    Column("payload_json", Text, nullable=False, default="{}"),
    Column("expires_at", ISO, nullable=False),
    ForeignKeyConstraint(["delivery_id"], ["telegram_deliveries.id"]),
)

telegram_state = Table(
    "telegram_state",
    metadata,
    Column("key", TEXT, primary_key=True),
    Column("value", TEXT, nullable=False),
)

telegram_user_links = Table(
    "telegram_user_links",
    metadata,
    Column("tenant_id", UUID, primary_key=True),
    Column("user_id", UUID, primary_key=True),
    Column("chat_id", String(80), nullable=False),
    Column("telegram_username", String(120), nullable=True),
    Column("status", String(20), nullable=False, default="PENDING"),
    Column("linked_at", ISO, nullable=True),
    Column("blocked_at", ISO, nullable=True),
    Column("created_at", ISO, nullable=False, default=_now),
    Column("updated_at", ISO, nullable=False, default=_now),
    ForeignKeyConstraint(["tenant_id", "user_id"], ["users.tenant_id", "users.id"]),
    CheckConstraint("status IN ('PENDING','LINKED','BLOCKED')", name="ck_telegram_user_links_status"),
    UniqueConstraint("chat_id", name="uq_telegram_user_links_chat"),
)

Index("ix_telegram_user_links_tenant_status", telegram_user_links.c.tenant_id, telegram_user_links.c.status)

notification_outbox = Table(
    "notification_outbox",
    metadata,
    Column("id", UUID, primary_key=True),
    Column("tenant_id", UUID, nullable=False, index=True),
    Column("event_key", String(200), nullable=False),
    Column("event_type", String(60), nullable=False),
    Column("recipient_chat_id", String(80), nullable=True),
    Column("recipient_user_id", UUID, nullable=True),
    Column("payload_json", Text, nullable=False, default="{}"),
    Column("status", String(20), nullable=False, default="PENDING"),
    Column("attempts", NUMERIC, nullable=False, default=text("0")),
    Column("next_attempt_at", ISO, nullable=True),
    Column("last_error", Text, nullable=True),
    Column("sent_at", ISO, nullable=True),
    Column("created_at", ISO, nullable=False, default=_now),
    Column("updated_at", ISO, nullable=False, default=_now),
    ForeignKeyConstraint(["tenant_id"], ["tenants.id"]),
    CheckConstraint("status IN ('PENDING','SENT','FAILED')", name="ck_notification_outbox_status"),
    UniqueConstraint("event_key", name="uq_notification_outbox_event"),
)

Index("ix_notification_outbox_pending", notification_outbox.c.status, notification_outbox.c.next_attempt_at)

system_task_leases = Table(
    "system_task_leases",
    metadata,
    Column("task_name", String(80), primary_key=True),
    Column("lease_until", ISO, nullable=True),
    Column("last_run_at", ISO, nullable=True),
    Column("owner", String(80), nullable=True),
    Column("updated_at", ISO, nullable=False, default=_now),
)

quote_template = Table(
    "quote_template",
    metadata,
    Column("tenant_id", UUID, primary_key=True),
    Column("template_key", String(80), primary_key=True),
    Column("name", String(120), nullable=False),
    Column("config_json", Text, nullable=False, default="{}"),
    Column("is_active", NUMERIC, nullable=False, default=text("1")),
    Column("created_at", ISO, nullable=False, default=_now),
    Column("updated_at", ISO, nullable=False, default=_now),
    ForeignKeyConstraint(["tenant_id"], ["tenants.id"]),
)
