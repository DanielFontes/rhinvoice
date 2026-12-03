"""Allow explicit transactional removal of the last numbered documents."""

import sqlalchemy as sa
from alembic import op

revision = "0034"
down_revision = "0033"
branch_labels = None
depends_on = None

FUNCTIONS = {
    "rhinvoice_protect_document": "id",
    "rhinvoice_protect_document_lines": "document_id",
    "rhinvoice_protect_document_events": "document_id",
    "rhinvoice_protect_document_pdfs": "document_id",
    "rhinvoice_protect_document_attachments": "document_id",
}


def _delete_guard(column: str) -> str:
    return f"""
    IF TG_OP = 'DELETE' AND rhinvoice_removal_allowed(OLD.{column}) THEN
        RETURN OLD;
    END IF;
"""


SOURCE_GUARD = """
    IF TG_OP = 'UPDATE' AND NEW.source_id IS NULL
       AND rhinvoice_removal_allowed(OLD.source_id)
       AND (to_jsonb(OLD) - 'source_id') = (to_jsonb(NEW) - 'source_id') THEN
        RETURN NEW;
    END IF;
"""


def upgrade() -> None:
    op.execute("""
        CREATE FUNCTION rhinvoice_removal_allowed(document uuid) RETURNS boolean
        LANGUAGE sql STABLE AS $$
            SELECT COALESCE(document::text = ANY(string_to_array(
                current_setting('rhinvoice.removal_ids', true), ',')), false)
        $$;
    """)
    bind = op.get_bind()
    for name, column in FUNCTIONS.items():
        definition = bind.scalar(sa.text(
            "SELECT pg_get_functiondef(CAST(:name AS regprocedure))"
        ), {"name": name + "()"})
        guard = _delete_guard(column)
        if name == "rhinvoice_protect_document":
            guard += SOURCE_GUARD
        op.execute(definition.replace("BEGIN", "BEGIN" + guard, 1))


def downgrade() -> None:
    bind = op.get_bind()
    for name, column in FUNCTIONS.items():
        definition = bind.scalar(sa.text(
            "SELECT pg_get_functiondef(CAST(:name AS regprocedure))"
        ), {"name": name + "()"})
        definition = definition.replace(_delete_guard(column), "", 1)
        if name == "rhinvoice_protect_document":
            definition = definition.replace(SOURCE_GUARD, "", 1)
        op.execute(definition)
    op.execute("DROP FUNCTION rhinvoice_removal_allowed(uuid)")
