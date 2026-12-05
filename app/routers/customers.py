from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import CustomerCreate, CustomerResponse, CustomerUpdate

router = APIRouter(prefix="/customers", tags=["Customers"])


@router.post("", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def create_customer(payload: CustomerCreate, db: Session = Depends(get_db)):
    """Create a new supermarket customer."""
    return crud.create_customer(db, payload)


@router.get("", response_model=list[CustomerResponse])
def list_customers(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=200),
    search: str | None = Query(default=None, description="Filter by name, phone, or email"),
    db: Session = Depends(get_db),
):
    """List customers with optional pagination and search."""
    return crud.list_customers(db, skip=skip, limit=limit, search=search)


@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    """Get a single customer by ID."""
    return crud.get_customer(db, customer_id)


@router.put("/{customer_id}", response_model=CustomerResponse)
def replace_customer(customer_id: int, payload: CustomerCreate, db: Session = Depends(get_db)):
    """Full update of a customer record."""
    return crud.update_customer(db, customer_id, CustomerUpdate(**payload.model_dump()))


@router.patch("/{customer_id}", response_model=CustomerResponse)
def update_customer(customer_id: int, payload: CustomerUpdate, db: Session = Depends(get_db)):
    """Partial update of a customer record."""
    return crud.update_customer(db, customer_id, payload)


@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(customer_id: int, db: Session = Depends(get_db)):
    """Delete a customer by ID."""
    crud.delete_customer(db, customer_id)
