"""Internal costs and receipts of subcontracted work, separate from the sales document."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0031"
down_revision: str | None = "0030"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "supplier_costs",
        sa.Column("document_id", sa.Uuid(), sa.ForeignKey("documents.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("supplier", sa.String(200), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False),
        sa.Column("expected", sa.Numeric(12, 2), nullable=False),
        sa.Column("actual", sa.Numeric(12, 2)),
        sa.Column("reference", sa.String(100), nullable=False),
        sa.Column("reconciled", sa.Boolean(), nullable=False),
        sa.Column("paid", sa.Boolean(), nullable=False),
        sa.Column("file_name", sa.String(255)),
        sa.Column("receipt", sa.LargeBinary),
        sa.CheckConstraint("expected >= 0 AND actual >= 0", name="amounts"),
        sa.CheckConstraint("(file_name IS NULL) = (receipt IS NULL)", name="complete_receipt"),
        sa.CheckConstraint(
            "(NOT reconciled AND NOT paid) OR (actual IS NOT NULL AND reference <> '')",
            name="received",
        ),
    )


def downgrade() -> None:
    if op.get_bind().scalar(sa.text("SELECT EXISTS (SELECT 1 FROM supplier_costs)")):
        msg = "internal supplier costs exist: export or remove them before downgrading"
        raise RuntimeError(msg)
    op.drop_table("supplier_costs")
