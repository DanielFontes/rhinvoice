from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING, Protocol

from rhinvoice.application.common import PageRequest, SortDirection
from rhinvoice.domain.shared.clock import DEFAULT_TIMEZONE

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import date, datetime
    from uuid import UUID
    from zoneinfo import ZoneInfo

    from rhinvoice.application.common import Page
    from rhinvoice.domain.document.attachment import Attachment
    from rhinvoice.domain.document.calculation import Totals
    from rhinvoice.domain.document.document import (
        DisplayStatus,
        Document,
        DocumentOrigin,
        DocumentStatus,
        DocumentType,
    )
    from rhinvoice.domain.document.supplier_cost import SupplierCost
    from rhinvoice.domain.document.write_off import WriteOff
    from rhinvoice.domain.shared.money import Currency, Money


@dataclass(frozen=True, slots=True)
class SupplierCostBreakdown:
    billed: Decimal = Decimal(0)
    estimated: Decimal = Decimal(0)
    """Expected net amounts only for jobs without an actual amount."""

    @property
    def total(self) -> Decimal:
        return self.billed + self.estimated


@dataclass(frozen=True, slots=True)
class OpenSupplierCosts:
    currency: Currency
    count: int
    total: Decimal
    estimated: Decimal


@dataclass(frozen=True, slots=True)
class DocumentIndex:
    """Denormalised values for lists, sorting, full-text search and the dashboard."""

    customer_name: str
    net: Money
    total: Money
    open_amount: Money
    written_off: Money
    """What is lost of a written-off invoice, else zero."""
    search_text: str


class DocumentSort(StrEnum):
    NUMBER = "number"
    ISSUE_DATE = "issue_date"
    DUE_DATE = "due_date"
    CUSTOMER = "customer"
    TOTAL = "total"
    CREATED_AT = "created_at"


@dataclass(frozen=True, slots=True)
class DocumentQuery:
    today: date
    types: frozenset[DocumentType]
    statuses: frozenset[DisplayStatus] = frozenset()
    """Empty: all statuses. "overdue" and "expired" are derived from the due date."""
    customer_id: UUID | None = None
    origin: DocumentOrigin | None = None
    """None: written here and imported ones."""
    year: int | None = None
    """Calendar year of the issue date (drafts: of the creation date)."""
    zone: ZoneInfo = DEFAULT_TIMEZONE
    """Time zone of the installation: the creation date of drafts is the local date."""
    search: str = ""
    sort: DocumentSort = DocumentSort.CREATED_AT
    direction: SortDirection = SortDirection.DESC
    page: PageRequest = field(default_factory=PageRequest)
    supplier_id: int | None = None
    supplier_unpaid: bool = False
    supplier_currency: Currency | None = None


@dataclass(frozen=True, slots=True)
class DocumentSummary:
    id: UUID
    type: DocumentType
    status: DocumentStatus
    display_status: DisplayStatus
    number: str | None
    customer_id: UUID
    customer_name: str
    subject: str
    issue_date: date | None
    due_date: date | None
    currency: Currency
    total: Money
    open_amount: Money
    created_at: datetime
    imported: bool = False
    """Issued by a program used before (see DocumentOrigin)."""


@dataclass(frozen=True, slots=True)
class CurrencyTotals:
    """Sums of the issued, not cancelled documents of a selection in one currency."""

    currency: Currency
    count: int
    total: Money
    open: Money


@dataclass(frozen=True, slots=True)
class DocumentFacets:
    """What a list shows around its rows: totals, counts per status and the years."""

    totals: list[CurrencyTotals]
    """Of the whole selection (all pages), including the status filter."""
    status_counts: dict[DisplayStatus, int]
    """Of the selection without the status filter, for the view buttons.

    Cancellation invoices are not counted: the views per status show invoices only.
    """
    years: list[int]
    """Years with documents of the selected types, newest first."""
    supplier_unpaid_count: int


@dataclass(frozen=True, slots=True)
class CurrencyFigures:
    currency: Currency
    open: Money
    overdue: Money
    paid: Money
    open_count: int
    overdue_count: int


@dataclass(frozen=True, slots=True)
class MonthlyRevenue:
    month: date
    """First day of the month."""
    currency: Currency
    net: Money
    supplier_costs: Decimal = Decimal(0)


@dataclass(frozen=True, slots=True)
class CustomerRevenue:
    customer_id: UUID
    customer_name: str
    """As on the latest document."""
    currency: Currency
    net: Money


@dataclass(frozen=True, slots=True)
class BadDebt:
    """A write-off with what reporting it needs: the invoice's totals and later payments."""

    write_off: WriteOff
    totals: Totals
    recoveries: tuple[tuple[date, Money], ...]
    """Day and amount of the payments that came in after the write-off."""


class DocumentRepository(Protocol):
    def get(self, document_id: UUID, *, for_update: bool = False) -> Document | None: ...
    def add(self, document: Document, index: DocumentIndex) -> None: ...
    def update(self, document: Document, index: DocumentIndex) -> None: ...
    def delete(self, document_id: UUID) -> None: ...
    def lock_for_removal(self) -> None: ...
    def has_newer_numbered(self, document: Document) -> bool: ...
    def delete_numbered(self, document_ids: Sequence[UUID]) -> None: ...
    def number_exists(self, document_type: DocumentType, number: str) -> bool: ...
    def latest_issue_date(self, document_type: DocumentType) -> date | None:
        """Issue date of the most recently dated issued document of the type."""
        ...

    def has_customer_business(self, customer_id: UUID, today: date) -> bool:
        """Check for invoices or quotes that are still open or have been accepted."""
        ...

    def search(self, query: DocumentQuery) -> Page[DocumentSummary]: ...
    def issued_between(self, start: date, end: date) -> list[Document]:
        """Issued invoices and cancellations (also imported ones) dated in the days.

        Never drafts or quotes; the order is left to the caller.
        """
        ...

    def facets(self, query: DocumentQuery) -> DocumentFacets: ...
    def costs_of(self, ids: Sequence[UUID]) -> dict[UUID, tuple[SupplierCost, str | None]]: ...
    def save_cost(self, document_id: UUID, cost: SupplierCost) -> None: ...
    def delete_cost(self, document_id: UUID) -> None: ...
    def save_receipt(self, document_id: UUID, name: str, content: bytes) -> None: ...
    def receipt(self, document_id: UUID) -> tuple[str, bytes] | None: ...

    def get_pdf(self, document_id: UUID) -> bytes | None:
        """Return the archived PDF of an issued document, if there is one."""
        ...

    def archive_pdf(
        self, document: Document, content: bytes, e_invoice: bytes | None = None
    ) -> None:
        """Store the PDF, its embedded e-invoice and the hash; none can be replaced."""
        ...

    def get_e_invoice(self, document_id: UUID) -> bytes | None:
        """Return the e-invoice embedded in the archived PDF, if there is one."""
        ...

    def add_attachment(self, attachment: Attachment, content: bytes) -> None:
        """Store a further file of a draft or an imported invoice; it can never be replaced."""
        ...

    def remove_attachment(self, document_id: UUID, attachment_id: UUID) -> None:
        """Remove a file of a draft; issued documents keep theirs."""
        ...

    def attachments(self, document_id: UUID) -> list[Attachment]: ...
    def attachments_of(self, document_ids: Sequence[UUID]) -> dict[UUID, list[Attachment]]:
        """List the attachments of several documents at once; those without any are left out."""
        ...

    def find_attachment(self, document_id: UUID, attachment_id: UUID) -> Attachment | None:
        """Return an attachment without its content."""
        ...

    def get_attachment(
        self, document_id: UUID, attachment_id: UUID
    ) -> tuple[Attachment, bytes] | None: ...

    def open_supplier_costs(self) -> list[OpenSupplierCosts]: ...
    def figures(self, today: date) -> list[CurrencyFigures]: ...
    def revenue_by_month(self, since: date, until: date | None = None) -> list[MonthlyRevenue]: ...
    def revenue_by_customer(self, since: date) -> list[CustomerRevenue]:
        """Net revenue per customer and currency of the invoices and cancellations since."""
        ...

    def revenue_between(self, start: date, end: date) -> dict[Currency, Money]:
        """Net revenue per currency of the invoices and cancellations issued in the days."""
        ...

    def supplier_costs_between(self, start: date, end: date) -> dict[Currency, SupplierCostBreakdown]:
        """Costs by their own currency and the issue date of the sales invoice."""
        ...

    def days_to_pay(self, since: date) -> list[tuple[Currency, int]]:
        """Days from issuing to the last payment of the invoices fully paid since.

        Imported invoices are left out: their payment dates are not known. So are
        written-off ones: what comes in after years says nothing about how customers pay.
        """
        ...

    def bad_debts(self) -> list[BadDebt]:
        """All write-offs, in the order they were dated."""
        ...

    def recent_events(self, limit: int, today: date) -> list[tuple[DocumentSummary, str, datetime]]:
        """Latest events across all documents, without imports: (document, event kind, time)."""
        ...
