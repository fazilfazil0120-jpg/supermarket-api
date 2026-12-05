from datetime import datetime
from decimal import Decimal
import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_optional_email(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip().lower()
    if not cleaned:
        return None
    if not EMAIL_REGEX.match(cleaned):
        raise ValueError("Invalid email format")
    return cleaned


def _validate_required_email(value: str) -> str:
    result = _validate_optional_email(value)
    if result is None:
        raise ValueError("Email address cannot be blank")
    return result


def _validate_phone(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    digits = re.sub(r"\D", "", cleaned)
    if len(digits) < 7 or len(digits) > 15:
        raise ValueError("Phone number must contain between 7 and 15 digits")
    return cleaned


# --- Customer Schemas ---


class CustomerBase(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=120, examples=["Arjun Kumar"])
    phone: str = Field(..., min_length=7, max_length=20, examples=["+91 9876543210"])
    email: str | None = Field(default=None, max_length=150, examples=["arjun@example.com"])
    address: str | None = Field(default=None, max_length=255, examples=["12 Anna Salai, Chennai"])
    loyalty_points: int = Field(default=0, ge=0, examples=[100])

    @field_validator("full_name")
    @classmethod
    def strip_full_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("full_name cannot be blank")
        return cleaned

    @field_validator("phone")
    @classmethod
    def check_phone(cls, value: str) -> str:
        result = _validate_phone(value)
        assert result is not None
        return result

    @field_validator("email")
    @classmethod
    def check_email(cls, value: str | None) -> str | None:
        return _validate_optional_email(value)


class CustomerCreate(CustomerBase):
    """Schema for creating a new customer."""


class CustomerUpdate(BaseModel):
    """Schema for partially or fully updating a customer."""

    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    phone: str | None = Field(default=None, min_length=7, max_length=20)
    email: str | None = Field(default=None, max_length=150)
    address: str | None = Field(default=None, max_length=255)
    loyalty_points: int | None = Field(default=None, ge=0)

    @field_validator("full_name")
    @classmethod
    def strip_full_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("full_name cannot be blank")
        return cleaned

    @field_validator("phone")
    @classmethod
    def check_phone(cls, value: str | None) -> str | None:
        return _validate_phone(value)

    @field_validator("email")
    @classmethod
    def check_email(cls, value: str | None) -> str | None:
        return _validate_optional_email(value)


class CustomerResponse(CustomerBase):
    """Schema returned for customer records."""

    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Product Schemas ---


class ProductBase(BaseModel):
    sku: str = Field(..., min_length=1, max_length=50, examples=["SKU-RICE-001"])
    name: str = Field(..., min_length=1, max_length=150, examples=["Basmati Rice 5kg"])
    category: str = Field(..., min_length=1, max_length=80, examples=["Grains"])
    price: Decimal = Field(..., gt=0, max_digits=10, decimal_places=2, examples=["450.00"])
    stock_quantity: int = Field(default=0, ge=0, examples=[50])
    unit: str = Field(default="pcs", min_length=1, max_length=30, examples=["bag"])
    is_active: bool = Field(default=True)

    @field_validator("sku", "name", "category", "unit")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank")
        return cleaned


class ProductCreate(ProductBase):
    """Schema for creating a new product."""


class ProductUpdate(BaseModel):
    """Schema for updating an existing product."""

    sku: str | None = Field(default=None, min_length=1, max_length=50)
    name: str | None = Field(default=None, min_length=1, max_length=150)
    category: str | None = Field(default=None, min_length=1, max_length=80)
    price: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)
    stock_quantity: int | None = Field(default=None, ge=0)
    unit: str | None = Field(default=None, min_length=1, max_length=30)
    is_active: bool | None = None

    @field_validator("sku", "name", "category", "unit")
    @classmethod
    def strip_non_empty(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank")
        return cleaned


class StockAdjustment(BaseModel):
    """Schema for adjusting product stock by a positive or negative delta."""

    delta: int = Field(..., examples=[-2])


class ProductResponse(ProductBase):
    """Schema returned for product records."""

    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Email Schemas ---


class CustomerEmailRequest(BaseModel):
    """Schema for sending an email when recipient is derived or supplied."""

    subject: str = Field(..., min_length=1, max_length=200, examples=["Supermarket Weekend Offer"])
    body: str = Field(..., min_length=1, examples=["Hello! Enjoy 10% off on fresh vegetables today."])
    html_body: str | None = Field(default=None, examples=["<h3>Weekend Offer</h3><p>Enjoy 10% off!</p>"])

    @field_validator("subject", "body")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be blank")
        return cleaned


class EmailSendRequest(CustomerEmailRequest):
    """Schema for sending an email to any recipient address."""

    to_email: str = Field(..., max_length=150, examples=["customer@example.com"])

    @field_validator("to_email")
    @classmethod
    def check_to_email(cls, value: str) -> str:
        return _validate_required_email(value)


class EmailSendResponse(BaseModel):
    """Response returned after an email is sent."""

    status: str = "sent"
    to_email: str
    subject: str
