from alembic import op
import sqlalchemy as sa

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def _columns(table: str) -> set[str]:
    inspector = sa.inspect(op.get_bind())
    if table not in inspector.get_table_names():
        return set()
    return {column["name"] for column in inspector.get_columns(table)}


def upgrade() -> None:
    if "description" not in _columns("catalog_items"):
        op.add_column(
            "catalog_items",
            sa.Column("description", sa.Text(), nullable=False, server_default=""),
        )
    if "customer_type" not in _columns("customers"):
        op.add_column(
            "customers",
            sa.Column("customer_type", sa.String(length=20), nullable=False, server_default="PERSONA"),
        )


def downgrade() -> None:
    if "customer_type" in _columns("customers"):
        op.drop_column("customers", "customer_type")
    if "description" in _columns("catalog_items"):
        op.drop_column("catalog_items", "description")
