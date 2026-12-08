"""Give each subcontractor a stable ID and link existing internal costs."""

from collections.abc import Sequence
from importlib import import_module

import sqlalchemy as sa
from alembic import op

revision = "0032"
down_revision = "0031"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Upstream also used revision 0031. Its installations already have currencies,
    # but still need the fork's supplier costs before this migration can link them.
    if not sa.inspect(op.get_bind()).has_table("supplier_costs"):
        import_module(
            "rhinvoice.infrastructure.db.migrations.versions.0031_supplier_costs"
        ).upgrade()
    op.create_table(
        "suppliers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("street", sa.String(150), nullable=False, server_default=""),
        sa.Column("postal_code", sa.String(16), nullable=False, server_default=""),
        sa.Column("city", sa.String(80), nullable=False, server_default=""),
        sa.Column("email", sa.String(254), nullable=False, server_default=""),
        sa.Column("archived", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("uq_suppliers_name", "suppliers", [sa.text("lower(name)")], unique=True)
    op.add_column("supplier_costs", sa.Column("supplier_id", sa.Integer()))
    op.execute("""
        INSERT INTO suppliers (name)
        SELECT min(trim(supplier)) FROM supplier_costs
        GROUP BY lower(trim(supplier)) ORDER BY lower(trim(supplier))
    """)
    op.execute("""
        UPDATE supplier_costs AS c SET supplier_id = s.id FROM suppliers AS s
        WHERE lower(trim(c.supplier)) = lower(s.name)
    """)
    op.alter_column("supplier_costs", "supplier_id", nullable=False)
    op.create_foreign_key("fk_supplier_costs_supplier_id_suppliers", "supplier_costs", "suppliers",
                          ["supplier_id"], ["id"], ondelete="RESTRICT")
    op.create_index("ix_supplier_costs_supplier_id", "supplier_costs", ["supplier_id"])


def downgrade() -> None:
    if op.get_bind().scalar(sa.text("SELECT EXISTS (SELECT 1 FROM suppliers)")):
        raise RuntimeError("downgrading would discard supplier master data")
    op.drop_column("supplier_costs", "supplier_id")
    op.drop_table("suppliers")
