from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def _has_column(table: str, column: str) -> bool:
    return column in {item["name"] for item in sa.inspect(op.get_bind()).get_columns(table)}


def upgrade() -> None:
    if not _has_column("categories", "deleted_at"):
        op.add_column("categories", sa.Column("deleted_at", sa.String(length=40), nullable=True))
    if not _has_column("taxes", "deleted_at"):
        op.add_column("taxes", sa.Column("deleted_at", sa.String(length=40), nullable=True))


def downgrade() -> None:
    if _has_column("taxes", "deleted_at"):
        op.drop_column("taxes", "deleted_at")
    if _has_column("categories", "deleted_at"):
        op.drop_column("categories", "deleted_at")
