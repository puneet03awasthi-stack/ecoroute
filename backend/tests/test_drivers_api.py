"""Integration tests for Drivers API endpoints."""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

SAMPLE_DRIVER = {
    "name": "Test Driver",
    "email": f"test_{__name__}@ecoroute.dev",
    "phone": "9876543210",
    "vehicle_type": "van",
    "capacity_kg": 50.0,
    "current_lat": 26.4499,
    "current_lng": 80.3319,
}


class TestCreateDriver:
    """Test POST /api/v1/drivers/"""

    def test_create_driver_success(self):
        import uuid
        driver = {**SAMPLE_DRIVER, "email": f"test_{uuid.uuid4().hex[:8]}@ecoroute.dev"}
        response = client.post("/api/v1/drivers/", json=driver)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test Driver"
        assert data["is_active"] == True

    def test_create_driver_invalid_vehicle_type(self):
        import uuid
        driver = {
            **SAMPLE_DRIVER,
            "email": f"test_{uuid.uuid4().hex[:8]}@ecoroute.dev",
            "vehicle_type": "helicopter",
        }
        response = client.post("/api/v1/drivers/", json=driver)
        assert response.status_code == 422

    def test_create_driver_missing_name(self):
        response = client.post("/api/v1/drivers/", json={"email": "x@y.com"})
        assert response.status_code == 422


class TestListDrivers:
    """Test GET /api/v1/drivers/"""

    def test_list_drivers(self):
        response = client.get("/api/v1/drivers/")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_list_active_drivers_only(self):
        response = client.get("/api/v1/drivers/?active_only=true")
        assert response.status_code == 200


class TestUpdateDriverLocation:
    """Test PATCH /api/v1/drivers/{id}/location"""

    def test_update_location(self):
        import uuid
        driver = {**SAMPLE_DRIVER, "email": f"test_{uuid.uuid4().hex[:8]}@ecoroute.dev"}
        create_res = client.post("/api/v1/drivers/", json=driver)
        if create_res.status_code == 201:
            driver_id = create_res.json()["id"]
            response = client.patch(
                f"/api/v1/drivers/{driver_id}/location",
                json={"lat": 26.46, "lng": 80.34},
            )
            assert response.status_code == 200
            assert float(response.json()["current_lat"]) == pytest.approx(26.46, abs=0.001)

    def test_update_location_invalid_coords(self):
        import uuid
        driver = {**SAMPLE_DRIVER, "email": f"test_{uuid.uuid4().hex[:8]}@ecoroute.dev"}
        create_res = client.post("/api/v1/drivers/", json=driver)
        if create_res.status_code == 201:
            driver_id = create_res.json()["id"]
            response = client.patch(
                f"/api/v1/drivers/{driver_id}/location",
                json={"lat": 999, "lng": 80.34},
            )
            assert response.status_code == 422
