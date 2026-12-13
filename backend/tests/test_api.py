from fastapi.testclient import TestClient

from vigilant_x.main import create_app


def test_health_is_explicit_about_mock_runtime() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "qnx_execution": False,
        "adapter_mode": "mock",
        "vehicle_count": 0,
        "telemetry_clients": 0,
    }


def test_websocket_telemetry_returns_advisory_assessment() -> None:
    body = {
        "vehicle_id": "api-test",
        "sequence": 7,
        "observed_at": "2026-01-01T00:00:00Z",
        "gps": {
            "latitude_deg": 33.7,
            "longitude_deg": 73.0,
            "speed_mps": 4.0,
            "course_deg": 90.0,
            "accuracy_m": 3.0,
            "observed_at": "2026-01-01T00:00:00Z",
        },
        "imu": {
            "acceleration_x_mps2": 0,
            "acceleration_y_mps2": 0,
            "acceleration_z_mps2": 9.8,
            "angular_rate_x_rps": 0,
            "angular_rate_y_rps": 0,
            "angular_rate_z_rps": 0,
            "observed_at": "2026-01-01T00:00:00Z",
        },
    }
    with TestClient(create_app()) as client:
        with client.websocket_connect("/ws/telemetry") as socket:
            initial = socket.receive_json()
            assert initial["type"] == "fleet_snapshot"
            assert initial["vehicles"] == []
            socket.send_json(body)
            response = socket.receive_json()

    assert response["type"] == "fleet_snapshot"
    accepted = response["vehicles"][0]
    assert accepted["frame"]["vehicle_id"] == "api-test"
    assert accepted["adapter_mode"] == "mock"
    assert accepted["qnx_execution"] is False
    assert accepted["risk"]["advisory_only"] is True
    assert accepted["risk"]["direct_vehicle_control"] is False


def test_rest_ingestion_updates_fleet_and_recent_events() -> None:
    body = {
        "vehicle_id": "rest-car",
        "sequence": 1,
        "observed_at": "2026-01-01T00:00:00Z",
        "gps": {
            "latitude_deg": 33.7,
            "longitude_deg": 73.0,
            "speed_mps": 4.0,
            "course_deg": 90.0,
            "accuracy_m": 3.0,
            "observed_at": "2026-01-01T00:00:00Z",
        },
        "imu": {
            "acceleration_x_mps2": 0,
            "acceleration_y_mps2": 0,
            "acceleration_z_mps2": 9.8,
            "angular_rate_x_rps": 0,
            "angular_rate_y_rps": 0,
            "angular_rate_z_rps": 0,
            "observed_at": "2026-01-01T00:00:00Z",
        },
    }
    with TestClient(create_app()) as client:
        accepted = client.post("/api/v1/telemetry", json=body)
        fleet = client.get("/api/v1/vehicles")
        events = client.get("/api/v1/events")

    assert accepted.status_code == 200
    assert accepted.json()["qnx_execution"] is False
    assert fleet.json()["vehicles"][0]["frame"]["vehicle_id"] == "rest-car"
    assert events.json()[0]["frame"]["sequence"] == 1
    assert fleet.json()["recent_events"][0]["vehicle_id"] == "rest-car"


def test_rest_ingestion_rejects_replayed_or_out_of_order_sequences() -> None:
    body = {
        "vehicle_id": "sequence-car",
        "sequence": 2,
        "observed_at": "2026-01-01T00:00:00Z",
        "gps": {
            "latitude_deg": 33.7, "longitude_deg": 73.0, "speed_mps": 4.0,
            "course_deg": 90.0, "accuracy_m": 3.0, "observed_at": "2026-01-01T00:00:00Z",
        },
        "imu": {
            "acceleration_x_mps2": 0, "acceleration_y_mps2": 0, "acceleration_z_mps2": 9.8,
            "angular_rate_x_rps": 0, "angular_rate_y_rps": 0, "angular_rate_z_rps": 0,
            "observed_at": "2026-01-01T00:00:00Z",
        },
    }
    with TestClient(create_app()) as client:
        first = client.post("/api/v1/telemetry", json=body)
        replay = client.post("/api/v1/telemetry", json=body)

    assert first.status_code == 200
    assert replay.status_code == 409


def test_websocket_broadcasts_ingestion_to_dashboard_clients() -> None:
    body = {
        "vehicle_id": "broadcast-car",
        "sequence": 1,
        "observed_at": "2026-01-01T00:00:00Z",
        "gps": {
            "latitude_deg": 33.7,
            "longitude_deg": 73.0,
            "speed_mps": 4.0,
            "course_deg": 90.0,
            "accuracy_m": 3.0,
            "observed_at": "2026-01-01T00:00:00Z",
        },
        "imu": {
            "acceleration_x_mps2": 0,
            "acceleration_y_mps2": 0,
            "acceleration_z_mps2": 9.8,
            "angular_rate_x_rps": 0,
            "angular_rate_y_rps": 0,
            "angular_rate_z_rps": 0,
            "observed_at": "2026-01-01T00:00:00Z",
        },
    }
    with TestClient(create_app()) as client:
        with client.websocket_connect("/ws/telemetry") as producer:
            with client.websocket_connect("/ws/telemetry") as dashboard:
                producer.receive_json()
                dashboard.receive_json()
                producer.send_json(body)
                producer_snapshot = producer.receive_json()
                dashboard_snapshot = dashboard.receive_json()

    assert producer_snapshot == dashboard_snapshot
    assert dashboard_snapshot["vehicles"][0]["frame"]["vehicle_id"] == "broadcast-car"


def test_websocket_rejects_invalid_payload_without_echoing_details() -> None:
    with TestClient(create_app()) as client:
        with client.websocket_connect("/ws/telemetry") as socket:
            assert socket.receive_json()["type"] == "fleet_snapshot"
            socket.send_text('{"vehicle_id":"oops"}')
            message = socket.receive()

    assert message["type"] == "websocket.close"
    assert message["code"] == 1003
