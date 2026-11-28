from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("categories", sa.Column("deleted_at", sa.String(length=40), nullable=True))
    op.add_column("taxes", sa.Column("deleted_at", sa.String(length=40), nullable=True))


def downgrade() -> None:
    op.drop_column("taxes", "deleted_at")
    op.drop_column("categories", "deleted_at")
