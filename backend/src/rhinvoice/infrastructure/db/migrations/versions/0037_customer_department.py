"""The department of a company customer, printed right below its name (#118).

Every customer starts without one, so every address stays as before. Documents keep the
customer as it was on issuing; their snapshots gain the department only from now on.

Revision ID: 0037
Revises: 0036
Create Date: 2026-12-08 12:00:00.000000
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0037"
down_revision: str | None = "0036"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Upstream databases at revision 0032 already have the department.
    if any(c["name"] == "department" for c in sa.inspect(op.get_bind()).get_columns("customers")):
        return
    op.add_column(
        "customers",
        sa.Column("department", sa.String(70), server_default="", nullable=False),
    )


def downgrade() -> None:
    """Drop the column; departments would be lost, so it stops while one is set."""
    used = op.get_bind().execute(sa.text("SELECT count(*) FROM customers WHERE department <> ''"))
    if used.scalar_one():
        msg = "a customer has a department: it needs version 0.18 or later"
        raise RuntimeError(msg)
    op.drop_column("customers", "department")
