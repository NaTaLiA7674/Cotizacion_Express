from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

ISO = sa.String(length=40)
UUID = sa.String(length=36)

ORDER_STATE_MAP = {
    "CONFIRMADO": "EN_PROCESO",
    "FACTURADO": "COMPLETADO",
    "ANULADO": "CANCELADO",
}


def _inspector():
    return sa.inspect(op.get_bind())


def _has_table(table: str) -> bool:
    return table in _inspector().get_table_names()


def _has_column(table: str, column: str) -> bool:
    if not _has_table(table):
        return False
    return column in {item["name"] for item in _inspector().get_columns(table)}


def _has_index(table: str, name: str) -> bool:
    if not _has_table(table):
        return False
    return name in {item["name"] for item in _inspector().get_indexes(table)}


def _backfill_order_states() -> None:
    op.execute("UPDATE orders SET legacy_state = state")
    for old, new in ORDER_STATE_MAP.items():
        op.execute(f"UPDATE orders SET state = '{new}' WHERE state = '{old}'")
        op.execute(f"UPDATE order_events SET from_state = '{new}' WHERE from_state = '{old}'")
        op.execute(f"UPDATE order_events SET to_state = '{new}' WHERE to_state = '{old}'")


def _restore_order_states() -> None:
    for old, new in ORDER_STATE_MAP.items():
        op.execute(f"UPDATE orders SET state = '{old}' WHERE state = '{new}' AND legacy_state = '{old}'")
        op.execute(f"UPDATE order_events SET from_state = '{old}' WHERE from_state = '{new}'")
        op.execute(f"UPDATE order_events SET to_state = '{old}' WHERE to_state = '{new}'")


def upgrade() -> None:
    if not _has_column("tenant_settings", "pricing_rules_json"):
        op.add_column("tenant_settings", sa.Column("pricing_rules_json", sa.Text(), nullable=False, server_default="{}"))
    if not _has_column("tenant_settings", "pricing_rules_version"):
        op.add_column("tenant_settings", sa.Column("pricing_rules_version", sa.String(length=20), nullable=False, server_default="v1"))
    if not _has_column("catalog_items", "version"):
        op.add_column("catalog_items", sa.Column("version", sa.Integer(), nullable=False, server_default="1"))

    if not _has_column("quote_versions", "template_key"):
        op.add_column("quote_versions", sa.Column("template_key", sa.String(length=80), nullable=False, server_default="default"))

    if not _has_column("orders", "legacy_state"):
        op.add_column("orders", sa.Column("legacy_state", sa.String(length=40), nullable=True))
        _backfill_order_states()

    if not _has_column("telegram_pending_inputs", "flow"):
        with op.batch_alter_table("telegram_pending_inputs") as batch_op:
            batch_op.alter_column("delivery_id", existing_type=UUID, nullable=True)
            batch_op.add_column(sa.Column("flow", sa.String(length=40), nullable=False, server_default="RESPONSE"))
            batch_op.add_column(sa.Column("step", sa.String(length=40), nullable=False, server_default="CHOICE"))
            batch_op.add_column(sa.Column("payload_json", sa.Text(), nullable=False, server_default="{}"))

    if not _has_table("telegram_user_links"):
        op.create_table(
            "telegram_user_links",
            sa.Column("tenant_id", UUID, nullable=False),
            sa.Column("user_id", UUID, nullable=False),
            sa.Column("chat_id", sa.String(length=80), nullable=False),
            sa.Column("telegram_username", sa.String(length=120), nullable=True),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="PENDING"),
            sa.Column("linked_at", ISO, nullable=True),
            sa.Column("blocked_at", ISO, nullable=True),
            sa.Column("created_at", ISO, nullable=False),
            sa.Column("updated_at", ISO, nullable=False),
            sa.ForeignKeyConstraint(["tenant_id", "user_id"], ["users.tenant_id", "users.id"]),
            sa.CheckConstraint("status IN ('PENDING','LINKED','BLOCKED')", name="ck_telegram_user_links_status"),
            sa.UniqueConstraint("chat_id", name="uq_telegram_user_links_chat"),
            sa.PrimaryKeyConstraint("tenant_id", "user_id"),
        )
    if not _has_index("telegram_user_links", "ix_telegram_user_links_tenant_status"):
        op.create_index("ix_telegram_user_links_tenant_status", "telegram_user_links", ["tenant_id", "status"])

    if not _has_table("notification_outbox"):
        op.create_table(
            "notification_outbox",
            sa.Column("id", UUID, nullable=False),
            sa.Column("tenant_id", UUID, nullable=False),
            sa.Column("event_key", sa.String(length=200), nullable=False),
            sa.Column("event_type", sa.String(length=60), nullable=False),
            sa.Column("recipient_chat_id", sa.String(length=80), nullable=True),
            sa.Column("recipient_user_id", UUID, nullable=True),
            sa.Column("payload_json", sa.Text(), nullable=False),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="PENDING"),
            sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("next_attempt_at", ISO, nullable=True),
            sa.Column("last_error", sa.Text(), nullable=True),
            sa.Column("sent_at", ISO, nullable=True),
            sa.Column("created_at", ISO, nullable=False),
            sa.Column("updated_at", ISO, nullable=False),
            sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"]),
            sa.CheckConstraint("status IN ('PENDING','SENT','FAILED')", name="ck_notification_outbox_status"),
            sa.UniqueConstraint("event_key", name="uq_notification_outbox_event"),
            sa.PrimaryKeyConstraint("id"),
        )
    if not _has_index("notification_outbox", "ix_notification_outbox_tenant_id"):
        op.create_index("ix_notification_outbox_tenant_id", "notification_outbox", ["tenant_id"])
    if not _has_index("notification_outbox", "ix_notification_outbox_pending"):
        op.create_index("ix_notification_outbox_pending", "notification_outbox", ["status", "next_attempt_at"])

    if not _has_table("system_task_leases"):
        op.create_table(
            "system_task_leases",
            sa.Column("task_name", sa.String(length=80), nullable=False),
            sa.Column("lease_until", ISO, nullable=True),
            sa.Column("last_run_at", ISO, nullable=True),
            sa.Column("owner", sa.String(length=80), nullable=True),
            sa.Column("updated_at", ISO, nullable=False),
            sa.PrimaryKeyConstraint("task_name"),
        )

    if not _has_table("quote_template"):
        op.create_table(
            "quote_template",
            sa.Column("tenant_id", UUID, nullable=False),
            sa.Column("template_key", sa.String(length=80), nullable=False),
            sa.Column("name", sa.String(length=120), nullable=False),
            sa.Column("config_json", sa.Text(), nullable=False, server_default="{}"),
            sa.Column("is_active", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("created_at", ISO, nullable=False),
            sa.Column("updated_at", ISO, nullable=False),
            sa.ForeignKeyConstraint(["tenant_id"], ["tenants.id"]),
            sa.PrimaryKeyConstraint("tenant_id", "template_key"),
        )


def downgrade() -> None:
    if _has_table("quote_template"):
        op.drop_table("quote_template")
    if _has_table("system_task_leases"):
        op.drop_table("system_task_leases")
    if _has_table("notification_outbox"):
        op.drop_table("notification_outbox")
    if _has_table("telegram_user_links"):
        op.drop_table("telegram_user_links")

    if _has_column("telegram_pending_inputs", "payload_json"):
        with op.batch_alter_table("telegram_pending_inputs") as batch_op:
            batch_op.drop_column("payload_json")
            batch_op.drop_column("step")
            batch_op.drop_column("flow")
            batch_op.alter_column("delivery_id", existing_type=UUID, nullable=False)

    if _has_column("orders", "legacy_state"):
        _restore_order_states()
        op.drop_column("orders", "legacy_state")
    if _has_column("quote_versions", "template_key"):
        op.drop_column("quote_versions", "template_key")
    if _has_column("catalog_items", "version"):
        op.drop_column("catalog_items", "version")
    if _has_column("tenant_settings", "pricing_rules_version"):
        op.drop_column("tenant_settings", "pricing_rules_version")
    if _has_column("tenant_settings", "pricing_rules_json"):
        op.drop_column("tenant_settings", "pricing_rules_json")
