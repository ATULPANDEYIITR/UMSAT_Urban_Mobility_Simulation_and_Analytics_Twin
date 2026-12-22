from fastapi.testclient import TestClient

from umsat.api import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_simulation_endpoint_returns_analytics() -> None:
    response = client.post(
        "/api/v1/simulations",
        json={
            "name": "API scenario",
            "nodes": [{"id": "A"}, {"id": "B"}],
            "roads": [
                {
                    "id": "R1",
                    "source": "A",
                    "target": "B",
                    "length_km": 2,
                    "free_flow_speed_kph": 30,
                    "capacity_vehicles_per_hour": 500,
                }
            ],
            "trips": [
                {"id": "T1", "origin": "A", "destination": "B", "departure_minute": 0}
            ],
            "duration_minutes": 30,
            "time_step_minutes": 5,
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["summary"]["completed_trips"] == 1
    assert body["trips"][0]["route_road_ids"] == ["R1"]


def test_invalid_simulation_payload_returns_422() -> None:
    response = client.post("/api/v1/simulations", json={"unexpected": "field"})
    assert response.status_code == 422
