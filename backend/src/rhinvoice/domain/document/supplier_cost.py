"""Internal purchase cost of the work covered by one sales invoice."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from rhinvoice.domain.document.document import DocumentEvent, EventKind

from rhinvoice.domain.shared.errors import ValidationError
from rhinvoice.domain.shared.money import Currency
from rhinvoice.domain.shared.text import clean_text


@dataclass(frozen=True, slots=True)
class SupplierCost:
    supplier: str
    currency: Currency
    expected: Decimal
    actual: Decimal | None = None
    reference: str = ""
    reconciled: bool = False
    paid: bool = False
    supplier_id: int | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "supplier", clean_text(self.supplier, "supplier", max_length=200, required=True)
        )
        object.__setattr__(self, "reference", clean_text(self.reference, "reference", max_length=100))
        for amount in (self.expected, self.actual):
            if amount is not None and (
                not amount.is_finite() or not 0 <= amount < 10**10 or amount != round(amount, 2)
            ):
                raise ValidationError("amount", "expected a non-negative amount in minor units")
        if (self.reconciled or self.paid) and (self.actual is None or not self.reference):
            raise ValidationError("reference", "enter the supplier invoice number and actual cost")

    @property
    def invoice_label(self) -> str:
        return " · ".join(part for part in (self.supplier, self.reference) if part)

    def history_since(self, previous: SupplierCost | None, now: datetime) -> list[DocumentEvent]:
        events = []
        context_changed = previous is None or (previous.supplier_id, previous.currency) != (
            self.supplier_id, self.currency
        )
        if context_changed or (previous and previous.expected != self.expected):
            detail = f"{self.expected:.2f} {self.currency}\n{self.supplier}"
            events.append(DocumentEvent(now, EventKind.SUPPLIER_ESTIMATED, detail))

        old_invoice = (previous.actual, previous.reference) if previous else (None, "")
        invoice = (self.actual, self.reference)
        if invoice != old_invoice or (context_changed and invoice != (None, "")):
            kind = (
                EventKind.SUPPLIER_INVOICE_RECORDED
                if old_invoice == (None, "")
                else EventKind.SUPPLIER_INVOICE_CHANGED
            )
            detail = self.invoice_label
            if self.actual is not None:
                detail = f"{self.actual:.2f} {self.currency}\n{detail}"
            events.append(DocumentEvent(now, kind, detail))
        if self.reconciled != bool(previous and previous.reconciled):
            kind = (
                EventKind.SUPPLIER_RECONCILED if self.reconciled else EventKind.SUPPLIER_UNRECONCILED
            )
            events.append(DocumentEvent(now, kind, self.invoice_label))
        if self.paid != bool(previous and previous.paid):
            kind = EventKind.SUPPLIER_PAID if self.paid else EventKind.SUPPLIER_UNPAID
            events.append(DocumentEvent(now, kind, self.invoice_label))
        return events

    @property
    def variance(self) -> Decimal | None:
        return None if self.actual is None else self.actual - self.expected


@dataclass(frozen=True, slots=True)
class SupplierInvoicePayment:
    supplier_id: int
    currency: Currency
    actual: Decimal
    reference: str
