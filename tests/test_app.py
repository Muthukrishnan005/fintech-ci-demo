"""Automated tests for the fintech service, run by pytest."""

import pytest

from fintech_app.app import app


@pytest.fixture
def client():
    """A Flask test client that sends requests without starting a server."""
    app.config["TESTING"] = True
    return app.test_client()


def test_app_info(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.get_json()["service"] == "fintech-transaction-service"


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "UP"}


def test_existing_transaction_status(client):
    response = client.get("/transactions/TXN1001")
    assert response.status_code == 200
    assert response.get_json()["status"] == "SUCCESS"


def test_unknown_transaction_returns_404(client):
    response = client.get("/transactions/TXN9999")
    assert response.status_code == 404


def test_valid_transaction(client):
    response = client.post(
        "/transactions/validate", json={"amount": 500, "currency": "INR"}
    )
    assert response.status_code == 200
    assert response.get_json()["valid"] is True


def test_negative_amount_is_rejected(client):
    response = client.post(
        "/transactions/validate", json={"amount": -10, "currency": "INR"}
    )
    assert response.status_code == 400
    assert "amount must be greater than 0" in response.get_json()["errors"]


def test_amount_above_limit_is_rejected(client):
    response = client.post(
        "/transactions/validate", json={"amount": 100001, "currency": "USD"}
    )
    assert response.status_code == 400


def test_unsupported_currency_is_rejected(client):
    response = client.post(
        "/transactions/validate", json={"amount": 100, "currency": "EUR"}
    )
    assert response.status_code == 400
