from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import (
    ProductCreate,
    ProductResponse,
    ProductUpdate,
    StockAdjustment,
)

router = APIRouter(prefix="/products", tags=["Products"])


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)):
    """Create a new supermarket product."""
    return crud.create_product(db, payload)


@router.get("", response_model=list[ProductResponse])
def list_products(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    search: str | None = Query(default=None, description="Filter by product name or SKU"),
    category: str | None = Query(default=None, description="Filter by exact category"),
    in_stock: bool | None = Query(default=None, description="Filter by stock availability"),
    is_active: bool | None = Query(default=None, description="Filter by active status"),
    db: Session = Depends(get_db),
):
    """List products with optional pagination and filters."""
    return crud.list_products(
        db,
        skip=skip,
        limit=limit,
        search=search,
        category=category,
        in_stock=in_stock,
        is_active=is_active,
    )


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)):
    """Get a single product by ID."""
    return crud.get_product(db, product_id)


@router.put("/{product_id}", response_model=ProductResponse)
def replace_product(product_id: int, payload: ProductCreate, db: Session = Depends(get_db)):
    """Full update of a product record."""
    return crud.update_product(db, product_id, ProductUpdate(**payload.model_dump()))


@router.patch("/{product_id}", response_model=ProductResponse)
def update_product(product_id: int, payload: ProductUpdate, db: Session = Depends(get_db)):
    """Partial update of a product record."""
    return crud.update_product(db, product_id, payload)


@router.patch("/{product_id}/stock", response_model=ProductResponse)
def adjust_stock(product_id: int, payload: StockAdjustment, db: Session = Depends(get_db)):
    """Increase or decrease product stock quantity by delta."""
    return crud.adjust_product_stock(db, product_id, payload.delta)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    """Delete a product by ID."""
    crud.delete_product(db, product_id)
