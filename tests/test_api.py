import pytest
from fastapi.testclient import TestClient

from app.main import _memory_velocity, app

client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_velocity_state() -> None:
    _memory_velocity.clear()


def test_health_endpoint() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data


def test_rules_endpoint() -> None:
    response = client.get("/api/v1/rules")
    assert response.status_code == 200
    data = response.json()
    assert "high_amount_threshold" in data
    assert "max_tx_per_minute" in data
    assert "risky_countries" in data


def test_approve_normal_transaction() -> None:
    payload = {
        "user_id": "user_1",
        "amount": 150.0,
        "currency": "USD",
        "country": "US",
    }
    response = client.post("/api/v1/check", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["verdict"] == "APPROVE"
    assert data["risk_score"] == 0
    assert data["triggered_rules"] == []


def test_review_high_amount() -> None:
    payload = {
        "user_id": "user_2",
        "amount": 15000.0,
        "currency": "USD",
        "country": "DE",
    }
    response = client.post("/api/v1/check", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["verdict"] == "REVIEW"
    assert data["risk_score"] == 40
    assert "HIGH_AMOUNT" in data["triggered_rules"]


def test_block_high_amount_and_risky_country() -> None:
    payload = {
        "user_id": "user_3",
        "amount": 25000.0,
        "currency": "USD",
        "country": "KP",
    }
    response = client.post("/api/v1/check", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["verdict"] == "BLOCK"
    assert data["risk_score"] == 75
    assert set(data["triggered_rules"]) == {"HIGH_AMOUNT", "RISKY_COUNTRY"}


def test_velocity_rule_triggers_after_limit() -> None:
    payload = {
        "user_id": "spam_user",
        "amount": 50.0,
        "currency": "USD",
        "country": "US",
    }
    last_response = None
    for _ in range(6):
        last_response = client.post("/api/v1/check", json=payload)

    assert last_response is not None
    assert last_response.status_code == 200
    data = last_response.json()
    assert data["verdict"] == "REVIEW"
    assert "HIGH_VELOCITY" in data["triggered_rules"]
    assert data["tx_count_last_minute"] == 6


def test_invalid_amount_returns_422() -> None:
    payload = {
        "user_id": "user_4",
        "amount": -100.0,
        "currency": "USD",
        "country": "US",
    }
    response = client.post("/api/v1/check", json=payload)
    assert response.status_code == 422


def test_metrics_endpoint() -> None:
    client.post(
        "/api/v1/check",
        json={"user_id": "metrics_user", "amount": 100.0, "currency": "USD", "country": "US"},
    )
    response = client.get("/metrics")
    assert response.status_code == 200
    assert "http_requests_total" in response.text
    assert "fraudshield_verdicts_total" in response.text
