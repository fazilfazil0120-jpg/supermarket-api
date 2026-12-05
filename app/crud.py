from typing import Any, TypeVar

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Customer, Product
from app.schemas import CustomerCreate, CustomerUpdate, ProductCreate, ProductUpdate

ModelT = TypeVar("ModelT", Customer, Product)


def _commit_and_refresh(db: Session, instance: ModelT, conflict_detail: str) -> ModelT:
    """Commit the current transaction and refresh the instance, converting duplicate key errors."""
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=conflict_detail,
        ) from exc
    db.refresh(instance)
    return instance


def _get_or_404(db: Session, model: type[ModelT], record_id: int, label: str) -> ModelT:
    """Fetch a record by primary key or raise HTTP 404."""
    record = db.get(model, record_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{label} with id={record_id} not found",
        )
    return record


def _apply_updates(instance: Any, payload: dict[str, Any]) -> None:
    """Apply non-excluded field updates onto an ORM instance."""
    for field, value in payload.items():
        setattr(instance, field, value)


# --- Customer CRUD ---


def create_customer(db: Session, data: CustomerCreate) -> Customer:
    customer = Customer(**data.model_dump())
    db.add(customer)
    return _commit_and_refresh(
        db,
        customer,
        "Customer with this phone or email already exists.",
    )


def list_customers(
    db: Session,
    skip: int = 0,
    limit: int = 50,
    search: str | None = None,
) -> list[Customer]:
    stmt = select(Customer)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Customer.full_name.ilike(pattern),
                Customer.phone.ilike(pattern),
                Customer.email.ilike(pattern),
            )
        )
    stmt = stmt.order_by(Customer.id.desc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def get_customer(db: Session, customer_id: int) -> Customer:
    return _get_or_404(db, Customer, customer_id, "Customer")


def update_customer(db: Session, customer_id: int, data: CustomerUpdate) -> Customer:
    customer = _get_or_404(db, Customer, customer_id, "Customer")
    updates = data.model_dump(exclude_unset=True)
    _apply_updates(customer, updates)
    return _commit_and_refresh(
        db,
        customer,
        "Customer with this phone or email already exists.",
    )


def delete_customer(db: Session, customer_id: int) -> None:
    customer = _get_or_404(db, Customer, customer_id, "Customer")
    db.delete(customer)
    db.commit()


# --- Product CRUD ---


def create_product(db: Session, data: ProductCreate) -> Product:
    product = Product(**data.model_dump())
    db.add(product)
    return _commit_and_refresh(
        db,
        product,
        "Product with this SKU already exists.",
    )


def list_products(
    db: Session,
    skip: int = 0,
    limit: int = 50,
    search: str | None = None,
    category: str | None = None,
    in_stock: bool | None = None,
    is_active: bool | None = None,
) -> list[Product]:
    stmt = select(Product)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(or_(Product.name.ilike(pattern), Product.sku.ilike(pattern)))
    if category:
        stmt = stmt.where(Product.category.ilike(category.strip()))
    if in_stock is True:
        stmt = stmt.where(Product.stock_quantity > 0)
    elif in_stock is False:
        stmt = stmt.where(Product.stock_quantity == 0)
    if is_active is not None:
        stmt = stmt.where(Product.is_active == is_active)

    stmt = stmt.order_by(Product.id.desc()).offset(skip).limit(limit)
    return list(db.scalars(stmt).all())


def get_product(db: Session, product_id: int) -> Product:
    return _get_or_404(db, Product, product_id, "Product")


def update_product(db: Session, product_id: int, data: ProductUpdate) -> Product:
    product = _get_or_404(db, Product, product_id, "Product")
    updates = data.model_dump(exclude_unset=True)
    _apply_updates(product, updates)
    return _commit_and_refresh(
        db,
        product,
        "Product with this SKU already exists.",
    )


def adjust_product_stock(db: Session, product_id: int, delta: int) -> Product:
    product = _get_or_404(db, Product, product_id, "Product")
    new_quantity = product.stock_quantity + delta
    if new_quantity < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient stock. Available: {product.stock_quantity}, requested change: {delta}",
        )
    product.stock_quantity = new_quantity
    return _commit_and_refresh(db, product, "Failed to update product stock.")


def delete_product(db: Session, product_id: int) -> None:
    product = _get_or_404(db, Product, product_id, "Product")
    db.delete(product)
    db.commit()
