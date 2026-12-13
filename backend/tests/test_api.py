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
            socket.send_json(body)
            response = socket.receive_json()

    assert response["status"] == "accepted"
    assert response["adapter_mode"] == "mock"
    assert response["risk"]["advisory_only"] is True
    assert response["risk"]["direct_vehicle_control"] is False


def test_websocket_rejects_invalid_payload_without_echoing_details() -> None:
    with TestClient(create_app()) as client:
        with client.websocket_connect("/ws/telemetry") as socket:
            socket.send_text('{"vehicle_id":"oops"}')
            message = socket.receive()

    assert message["type"] == "websocket.close"
    assert message["code"] == 1003
