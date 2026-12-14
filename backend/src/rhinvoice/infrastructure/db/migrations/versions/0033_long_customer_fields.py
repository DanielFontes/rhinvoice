"""Expand customer names and addresses to 254 characters per field."""

from importlib import import_module

import sqlalchemy as sa
from alembic import op

revision = "0033"
down_revision = "0032"
branch_labels = None
depends_on = None

_CUSTOMER_COLUMNS = (
    ("company_name", 70),
    ("contact_person", 70),
    ("first_name", 50),
    ("last_name", 50),
    ("street", 70),
    ("supplement", 70),
    ("city", 35),
    ("delivery_street", 70),
    ("delivery_supplement", 70),
    ("delivery_city", 35),
)


def upgrade() -> None:
    # Upstream revision 0032 added departments instead of the fork's supplier tables.
    if not sa.inspect(op.get_bind()).has_table("suppliers"):
        import_module("rhinvoice.infrastructure.db.migrations.versions.0032_suppliers").upgrade()
    for column, old_length in _CUSTOMER_COLUMNS:
        op.alter_column(
            "customers", column, existing_type=sa.String(old_length), type_=sa.String(254)
        )
    op.alter_column(
        "documents", "customer_name", existing_type=sa.String(200), type_=sa.String(509)
    )


def downgrade() -> None:
    # PostgreSQL refuses the downgrade if a value exceeds the old length.
    for column, old_length in _CUSTOMER_COLUMNS:
        op.alter_column(
            "customers", column, existing_type=sa.String(254), type_=sa.String(old_length)
        )
    op.alter_column(
        "documents", "customer_name", existing_type=sa.String(509), type_=sa.String(200)
    )
