from alembic import op
import sqlalchemy as sa

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def _columns() -> set[str]:
    inspector = sa.inspect(op.get_bind())
    return {column["name"] for column in inspector.get_columns("tenant_settings")}


def upgrade() -> None:
    if "discount_presets_json" not in _columns():
        op.add_column(
            "tenant_settings",
            sa.Column("discount_presets_json", sa.Text(), nullable=False, server_default="[]"),
        )


def downgrade() -> None:
    if "discount_presets_json" in _columns():
        op.drop_column("tenant_settings", "discount_presets_json")
