"""Master data and internal costs of subcontractors."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Protocol

from rhinvoice.application.common import optional_email
from rhinvoice.application.errors import NotFoundError
from rhinvoice.domain.shared.errors import ValidationError
from rhinvoice.domain.shared.text import clean_text

if TYPE_CHECKING:
    from decimal import Decimal
    from uuid import UUID

    from rhinvoice.application.common import Page, PageRequest
    from rhinvoice.application.uow import UnitOfWork, UnitOfWorkFactory
    from rhinvoice.domain.document.supplier_cost import SupplierCost
    from rhinvoice.domain.shared.money import Currency


@dataclass(frozen=True, slots=True)
class SupplierDetails:
    name: str
    street: str = ""
    postal_code: str = ""
    city: str = ""
    email: str = ""
    archived: bool = False

    def __post_init__(self) -> None:
        for key, size in (("name", 200), ("street", 150), ("postal_code", 16), ("city", 80)):
            value = clean_text(getattr(self, key), key, max_length=size, required=key == "name")
            object.__setattr__(self, key, value)
        email = optional_email(self.email)
        object.__setattr__(self, "email", str(email) if email else "")


@dataclass(frozen=True, slots=True)
class Supplier:
    id: int
    details: SupplierDetails


@dataclass(frozen=True, slots=True)
class SupplierTotal:
    supplier_id: int
    name: str
    currency: Currency
    jobs: int
    actual: Decimal
    outstanding_estimate: Decimal


class SupplierRepository(Protocol):
    def search(self, q: str, *, archived: bool, page: PageRequest) -> Page[Supplier]: ...
    def get(self, supplier_id: int, *, for_update: bool = False) -> Supplier | None: ...
    def create(self, details: SupplierDetails) -> Supplier: ...
    def update(self, supplier_id: int, details: SupplierDetails) -> Supplier | None: ...
    def by_name_or_create(self, name: str) -> Supplier: ...
    def totals(self) -> list[SupplierTotal]: ...


@dataclass(frozen=True, slots=True)
class SupplierHandlers:
    uow: UnitOfWorkFactory

    def search(self, q: str, *, archived: bool, page: PageRequest) -> Page[Supplier]:
        with self.uow() as uow:
            return uow.suppliers.search(q, archived=archived, page=page)

    def get(self, supplier_id: int) -> Supplier:
        with self.uow() as uow:
            supplier = uow.suppliers.get(supplier_id)
            if supplier is None:
                raise NotFoundError("supplier not found")
            return supplier

    def create(self, details: SupplierDetails) -> Supplier:
        with self.uow() as uow:
            supplier = uow.suppliers.create(details)
            uow.commit()
            return supplier

    def update(self, supplier_id: int, details: SupplierDetails) -> Supplier:
        with self.uow() as uow:
            supplier = uow.suppliers.update(supplier_id, details)
            if supplier is None:
                raise NotFoundError("supplier not found")
            uow.commit()
            return supplier

    def totals(self) -> list[SupplierTotal]:
        with self.uow() as uow:
            return uow.suppliers.totals()


def link_cost(uow: UnitOfWork, document_id: UUID, cost: SupplierCost) -> SupplierCost:
    # Older clients only sent a name. New clients keep the ID through renames.
    supplier = (
        uow.suppliers.by_name_or_create(cost.supplier)
        if cost.supplier_id is None
        else uow.suppliers.get(cost.supplier_id, for_update=True)
    )
    if supplier is None:
        raise NotFoundError("supplier not found")
    if supplier.details.archived:
        current = uow.documents.costs_of([document_id]).get(document_id)
        if current is None or current[0].supplier_id != supplier.id:
            raise ValidationError("supplier_id", "the supplier is archived", code="supplier_archived")
    return replace(cost, supplier_id=supplier.id, supplier=supplier.details.name)
