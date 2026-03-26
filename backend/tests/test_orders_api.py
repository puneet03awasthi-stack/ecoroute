"""Integration tests for Orders API endpoints.

These tests use FastAPI's TestClient which doesn't require
a running server — it calls the ASGI app directly in-process.

NOTE: These tests require a running PostgreSQL database.
For CI/CD, use docker-compose to spin up the test database.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

SAMPLE_ORDER = {
    "customer_name": "Test Customer",
    "customer_phone": "9876543210",
    "pickup_address": "HBTU Campus, Kanpur",
    "pickup_lat": 26.4499,
    "pickup_lng": 80.3319,
    "dropoff_address": "Kanpur Central, Kanpur",
    "dropoff_lat": 26.4535,
    "dropoff_lng": 80.3507,
    "package_weight_kg": 2.5,
    "priority": 0,
}


class TestCreateOrder:
    """Test POST /api/v1/orders/"""

    def test_create_order_success(self):
        response = client.post("/api/v1/orders/", json=SAMPLE_ORDER)
        assert response.status_code == 201
        data = response.json()
        assert data["customer_name"] == "Test Customer"
        assert data["status"] == "pending"
        assert "id" in data

    def test_create_order_missing_required_field(self):
        incomplete = {"customer_name": "Test"}
        response = client.post("/api/v1/orders/", json=incomplete)
        assert response.status_code == 422  # Validation error

    def test_create_order_invalid_latitude(self):
        bad_order = {**SAMPLE_ORDER, "pickup_lat": 999}
        response = client.post("/api/v1/orders/", json=bad_order)
        assert response.status_code == 422

    def test_create_order_invalid_priority(self):
        bad_order = {**SAMPLE_ORDER, "priority": 5}
        response = client.post("/api/v1/orders/", json=bad_order)
        assert response.status_code == 422


class TestListOrders:
    """Test GET /api/v1/orders/"""

    def test_list_orders(self):
        response = client.get("/api/v1/orders/")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_list_orders_with_status_filter(self):
        response = client.get("/api/v1/orders/?status=pending")
        assert response.status_code == 200

    def test_list_orders_invalid_status(self):
        response = client.get("/api/v1/orders/?status=invalid")
        assert response.status_code == 422

    def test_list_orders_pagination(self):
        response = client.get("/api/v1/orders/?page=1&limit=5")
        assert response.status_code == 200


class TestGetOrder:
    """Test GET /api/v1/orders/{id}"""

    def test_get_nonexistent_order(self):
        fake_id = "00000000-0000-0000-0000-000000000000"
        response = client.get(f"/api/v1/orders/{fake_id}")
        assert response.status_code == 404


class TestUpdateOrderStatus:
    """Test PATCH /api/v1/orders/{id}/status"""

    def test_update_status(self):
        # Create an order first
        create_res = client.post("/api/v1/orders/", json=SAMPLE_ORDER)
        if create_res.status_code == 201:
            order_id = create_res.json()["id"]
            response = client.patch(
                f"/api/v1/orders/{order_id}/status",
                json={"status": "assigned"},
            )
            assert response.status_code == 200
            assert response.json()["status"] == "assigned"

    def test_update_invalid_status(self):
        create_res = client.post("/api/v1/orders/", json=SAMPLE_ORDER)
        if create_res.status_code == 201:
            order_id = create_res.json()["id"]
            response = client.patch(
                f"/api/v1/orders/{order_id}/status",
                json={"status": "invalid_status"},
            )
            assert response.status_code == 422


class TestHealthEndpoints:
    """Test health and root endpoints."""

    def test_root(self):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["app"] == "EcoRoute"
        assert data["status"] == "running"

    def test_health(self):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"
