"""Different legacy number formats must not hide deletion of the last own invoice."""

from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace
from uuid import uuid4

from sqlalchemy import Engine, text

from rhinvoice.domain.document.document import DocumentType
from rhinvoice.infrastructure.db.repositories.documents import SqlDocumentRepository


def test_last_invoice_ignores_legacy_number_formats(engine: Engine) -> None:
    now = datetime(2026, 12, 1, tzinfo=UTC)
    document = SimpleNamespace(
        id=uuid4(), type=DocumentType.INVOICE, number="R20260045",
        issued_at=now, content=SimpleNamespace(issue_date=date(2026, 12, 1)),
    )
    with engine.begin() as connection:
        # Shadow only the columns read by the eligibility query, within this connection.
        connection.execute(text("""
            CREATE TEMPORARY TABLE documents (
                id uuid, type text, number text, issue_date date,
                issued_at timestamptz, origin text
            ) ON COMMIT DROP
        """))
        repository = SqlDocumentRepository(connection)
        insert = text("""
            INSERT INTO documents VALUES (
                :id, 'invoice', :number, :day, :issued, :origin
            )
        """)
        connection.execute(insert, {
            "id": uuid4(), "number": "RE-2023-163", "day": date(2023, 9, 21),
            "issued": now + timedelta(hours=1), "origin": "imported",
        })
        assert not repository.has_newer_numbered(document)

        connection.execute(insert, {
            "id": uuid4(), "number": "R20260046", "day": date(2026, 12, 1),
            "issued": now, "origin": "rhinvoice",
        })
        assert repository.has_newer_numbered(document)

        connection.execute(text("DELETE FROM pg_temp.documents WHERE number = 'R20260046'"))
        connection.execute(insert, {
            "id": uuid4(), "number": "R20260099", "day": date(2026, 11, 1),
            "issued": now, "origin": "imported",
        })
        assert repository.has_newer_numbered(document)
