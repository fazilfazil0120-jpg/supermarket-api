from collections.abc import Generator
from decimal import Decimal
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import settings
from app.database import Base, get_db
from app.main import app

# Disable MySQL auto-creation during isolated unit tests
settings.auto_create_tables = False

SQLALCHEMY_TEST_URL = "sqlite://"
test_engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db() -> Generator[Session, None, None]:
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.create_all(bind=test_engine)
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


client = TestClient(app)


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_customer_crud_flow():
    # Create
    create_resp = client.post(
        "/customers",
        json={
            "full_name": "Arjun Kumar",
            "phone": "+91 9876543210",
            "email": "arjun@example.com",
            "address": "12 Anna Salai, Chennai",
            "loyalty_points": 50,
        },
    )
    assert create_resp.status_code == 201
    customer = create_resp.json()
    customer_id = customer["id"]
    assert customer["full_name"] == "Arjun Kumar"
    assert customer["loyalty_points"] == 50

    # Duplicate phone -> 409 Conflict
    dup_resp = client.post(
        "/customers",
        json={
            "full_name": "Other Person",
            "phone": "+91 9876543210",
        },
    )
    assert dup_resp.status_code == 409

    # List & search
    list_resp = client.get("/customers", params={"search": "Arjun"})
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    # Get by ID
    get_resp = client.get(f"/customers/{customer_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["email"] == "arjun@example.com"

    # Partial update (PATCH)
    patch_resp = client.patch(
        f"/customers/{customer_id}",
        json={"loyalty_points": 120},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["loyalty_points"] == 120

    # Delete
    del_resp = client.delete(f"/customers/{customer_id}")
    assert del_resp.status_code == 204

    # Confirm deleted
    assert client.get(f"/customers/{customer_id}").status_code == 404


def test_product_crud_and_stock_flow():
    # Create
    create_resp = client.post(
        "/products",
        json={
            "sku": "SKU-RICE-001",
            "name": "Basmati Rice 5kg",
            "category": "Grains",
            "price": "450.00",
            "stock_quantity": 20,
            "unit": "bag",
            "is_active": True,
        },
    )
    assert create_resp.status_code == 201
    product = create_resp.json()
    product_id = product["id"]
    assert product["sku"] == "SKU-RICE-001"
    assert product["stock_quantity"] == 20

    # Duplicate SKU -> 409 Conflict
    dup_resp = client.post(
        "/products",
        json={
            "sku": "SKU-RICE-001",
            "name": "Another Rice",
            "category": "Grains",
            "price": "300.00",
        },
    )
    assert dup_resp.status_code == 409

    # Filter by category and in_stock
    list_resp = client.get("/products", params={"category": "Grains", "in_stock": True})
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    # Adjust stock (-5)
    stock_resp = client.patch(f"/products/{product_id}/stock", json={"delta": -5})
    assert stock_resp.status_code == 200
    assert stock_resp.json()["stock_quantity"] == 15

    # Insufficient stock (-100) -> 400 Bad Request
    bad_stock_resp = client.patch(f"/products/{product_id}/stock", json={"delta": -100})
    assert bad_stock_resp.status_code == 400

    # Update price (PATCH)
    patch_resp = client.patch(f"/products/{product_id}", json={"price": "475.50"})
    assert patch_resp.status_code == 200
    assert Decimal(patch_resp.json()["price"]) == Decimal("475.50")

    # Delete
    del_resp = client.delete(f"/products/{product_id}")
    assert del_resp.status_code == 204
    assert client.get(f"/products/{product_id}").status_code == 404


def test_send_custom_email_success(monkeypatch):
    monkeypatch.setattr(settings, "smtp_username", "shop@gmail.com")
    monkeypatch.setattr(settings, "smtp_password", "abcd efgh ijkl mnop")
    monkeypatch.setattr(settings, "smtp_from_email", "shop@gmail.com")

    mock_server = MagicMock()
    with patch("app.email_service.smtplib.SMTP") as mock_smtp:
        mock_smtp.return_value.__enter__.return_value = mock_server
        resp = client.post(
            "/emails/send",
            json={
                "to_email": "buyer@example.com",
                "subject": "Weekend Sale",
                "body": "Fresh mangoes at 20% off!",
                "html_body": "<p>Fresh mangoes at <b>20% off</b>!</p>",
            },
        )

    assert resp.status_code == 200
    assert resp.json() == {
        "status": "sent",
        "to_email": "buyer@example.com",
        "subject": "Weekend Sale",
    }
    mock_server.starttls.assert_called_once()
    mock_server.login.assert_called_once_with("shop@gmail.com", "abcd efgh ijkl mnop")
    mock_server.send_message.assert_called_once()


def test_send_email_without_smtp_config(monkeypatch):
    monkeypatch.setattr(settings, "smtp_username", "")
    monkeypatch.setattr(settings, "smtp_password", "")

    resp = client.post(
        "/emails/send",
        json={
            "to_email": "buyer@example.com",
            "subject": "Test",
            "body": "Hello",
        },
    )
    assert resp.status_code == 503


def test_send_email_to_customer_flow(monkeypatch):
    monkeypatch.setattr(settings, "smtp_username", "shop@gmail.com")
    monkeypatch.setattr(settings, "smtp_password", "app-password")

    # Customer with email
    cust_with_email = client.post(
        "/customers",
        json={
            "full_name": "Priya",
            "phone": "+91 9000011111",
            "email": "priya@example.com",
        },
    ).json()

    # Customer without email
    cust_no_email = client.post(
        "/customers",
        json={
            "full_name": "Karthik",
            "phone": "+91 9000022222",
        },
    ).json()

    mock_server = MagicMock()
    with patch("app.email_service.smtplib.SMTP") as mock_smtp:
        mock_smtp.return_value.__enter__.return_value = mock_server
        ok_resp = client.post(
            f"/emails/customer/{cust_with_email['id']}",
            json={"subject": "Loyalty Update", "body": "You earned 10 points!"},
        )
    assert ok_resp.status_code == 200
    assert ok_resp.json()["to_email"] == "priya@example.com"

    no_email_resp = client.post(
        f"/emails/customer/{cust_no_email['id']}",
        json={"subject": "Hello", "body": "Test"},
    )
    assert no_email_resp.status_code == 400
