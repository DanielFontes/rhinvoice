from __future__ import annotations

from dataclasses import asdict
from typing import TYPE_CHECKING

from sqlalchemy import String, case, cast, func, insert, or_, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert

from rhinvoice.application.common import Page
from rhinvoice.application.supplier.handlers import Supplier, SupplierDetails, SupplierTotal
from rhinvoice.domain.shared.money import Currency
from rhinvoice.infrastructure.db.tables import supplier_costs, suppliers

if TYPE_CHECKING:
    from sqlalchemy import Connection, RowMapping

    from rhinvoice.application.common import PageRequest


def _supplier(row: RowMapping) -> Supplier:
    return Supplier(row["id"], SupplierDetails(
        name=row["name"], street=row["street"], postal_code=row["postal_code"],
        city=row["city"], email=row["email"], archived=row["archived"],
    ))


class SqlSupplierRepository:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def search(self, q: str, *, archived: bool, page: PageRequest) -> Page[Supplier]:
        c = suppliers.c
        query = select(suppliers)
        if not archived:
            query = query.where(c.archived.is_(False))
        for word in q.split():
            query = query.where(or_(*(
                column.icontains(word, autoescape=True)
                for column in (c.name, c.city, c.email, c.postal_code, cast(c.id, String))
            )))
        total = self._connection.execute(select(func.count()).select_from(query.subquery())).scalar_one()
        rows = self._connection.execute(
            query.order_by(func.lower(c.name), c.id).offset(page.offset).limit(page.limit)
        ).mappings()
        return Page(items=[_supplier(row) for row in rows], total=total)

    def get(self, supplier_id: int, *, for_update: bool = False) -> Supplier | None:
        query = select(suppliers).where(suppliers.c.id == supplier_id)
        if for_update:
            query = query.with_for_update()
        row = self._connection.execute(query).mappings().first()
        return _supplier(row) if row is not None else None

    def create(self, details: SupplierDetails) -> Supplier:
        row = self._connection.execute(
            insert(suppliers).values(**asdict(details)).returning(suppliers)
        ).mappings().one()
        return _supplier(row)

    def update(self, supplier_id: int, details: SupplierDetails) -> Supplier | None:
        row = self._connection.execute(
            update(suppliers).where(suppliers.c.id == supplier_id)
            .values(**asdict(details)).returning(suppliers)
        ).mappings().first()
        return _supplier(row) if row is not None else None

    def by_name_or_create(self, name: str) -> Supplier:
        key = func.lower(suppliers.c.name)
        row = self._connection.execute(
            pg_insert(suppliers).values(name=name)
            .on_conflict_do_update(index_elements=[key], set_={"name": suppliers.c.name})
            .returning(suppliers)
        ).mappings().one()
        return _supplier(row)

    def totals(self) -> list[SupplierTotal]:
        c = supplier_costs.c
        actual = func.coalesce(func.sum(c.actual), 0)
        pending = func.sum(case((c.actual.is_(None), c.expected), else_=0))
        rows = self._connection.execute(
            select(suppliers.c.id, suppliers.c.name, c.currency, func.count(), actual, pending)
            .select_from(suppliers.join(supplier_costs))
            .group_by(suppliers.c.id, suppliers.c.name, c.currency)
            .order_by(c.currency, actual.desc(), func.lower(suppliers.c.name), suppliers.c.id)
        )
        return [SupplierTotal(key, name, Currency(currency), jobs, billed, expected)
                for key, name, currency, jobs, billed, expected in rows]
