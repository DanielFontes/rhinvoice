from typing import Annotated, Self

from fastapi import APIRouter, Query

from rhinvoice.api.dependencies import ContainerDep, CurrentUser
from rhinvoice.api.schemas import ERROR_RESPONSES, ApiModel, text
from rhinvoice.application.common import MAX_PAGE_SIZE, PageRequest
from rhinvoice.application.supplier.handlers import Supplier, SupplierDetails
from rhinvoice.domain.shared.money import Currency

router = APIRouter(prefix="/api/suppliers", tags=["suppliers"], responses=ERROR_RESPONSES)


class SupplierRequest(ApiModel):
    name: str = text(200, required=True)
    street: str = text(150)
    postal_code: str = text(16)
    city: str = text(80)
    email: str = text(254)
    archived: bool = False

    def details(self) -> SupplierDetails:
        return SupplierDetails(**self.model_dump())


class SupplierResponse(SupplierRequest):
    id: int

    @classmethod
    def of(cls, supplier: Supplier) -> Self:
        return cls(
            id=supplier.id, name=supplier.details.name, street=supplier.details.street,
            postal_code=supplier.details.postal_code, city=supplier.details.city,
            email=supplier.details.email, archived=supplier.details.archived,
        )


class SupplierPage(ApiModel):
    items: list[SupplierResponse]
    total: int


class SupplierTotalResponse(ApiModel):
    supplier_id: int
    name: str
    currency: Currency
    jobs: int
    actual: str
    outstanding_estimate: str


@router.get("")
def search_suppliers(
    _user: CurrentUser, container: ContainerDep, q: Annotated[str, Query(max_length=200)] = "",
    include_archived: bool = False, *, limit: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> SupplierPage:
    page = container.suppliers.search(q, archived=include_archived, page=PageRequest(limit, offset))
    return SupplierPage(items=[SupplierResponse.of(item) for item in page.items], total=page.total)


@router.post("", status_code=201)
def create_supplier(body: SupplierRequest, _user: CurrentUser, container: ContainerDep) -> SupplierResponse:
    return SupplierResponse.of(container.suppliers.create(body.details()))


@router.put("/{supplier_id}")
def update_supplier(supplier_id: int, body: SupplierRequest, _user: CurrentUser, container: ContainerDep) -> SupplierResponse:
    return SupplierResponse.of(container.suppliers.update(supplier_id, body.details()))


@router.get("/totals")
def supplier_totals(_user: CurrentUser, container: ContainerDep) -> list[SupplierTotalResponse]:
    return [
        SupplierTotalResponse(supplier_id=row.supplier_id, name=row.name, currency=row.currency,
                              jobs=row.jobs, actual=f"{row.actual:.2f}",
                              outstanding_estimate=f"{row.outstanding_estimate:.2f}")
        for row in container.suppliers.totals()
    ]


@router.get("/{supplier_id}")
def get_supplier(supplier_id: int, _user: CurrentUser, container: ContainerDep) -> SupplierResponse:
    return SupplierResponse.of(container.suppliers.get(supplier_id))
