from datetime import UTC, datetime

import pytest

from vigilant_x.qnx_adapter import MockSafetyEngineAdapter
from vigilant_x.schemas import SensorFrame
from vigilant_x.telemetry import InMemoryTelemetryRegistry, TelemetrySequenceConflict


def make_frame(vehicle_id: str, sequence: int) -> SensorFrame:
    observed_at = datetime.now(UTC)
    return SensorFrame.model_validate({
        "vehicle_id": vehicle_id,
        "sequence": sequence,
        "observed_at": observed_at.isoformat(),
        "gps": {
            "latitude_deg": 33.7,
            "longitude_deg": 73.0,
            "speed_mps": 4.0,
            "course_deg": 90.0,
            "accuracy_m": 2.0,
            "observed_at": observed_at.isoformat(),
        },
        "imu": {
            "acceleration_x_mps2": 0.0,
            "acceleration_y_mps2": 0.0,
            "acceleration_z_mps2": 9.8,
            "angular_rate_x_rps": 0.0,
            "angular_rate_y_rps": 0.0,
            "angular_rate_z_rps": 0.0,
            "observed_at": observed_at.isoformat(),
        },
    })


def test_registry_retains_latest_frame_for_each_vehicle_and_bounded_events() -> None:
    registry = InMemoryTelemetryRegistry(MockSafetyEngineAdapter(), max_vehicles=2, event_history=2)

    registry.ingest(make_frame("car-a", 1))
    registry.ingest(make_frame("car-b", 1))
    registry.ingest(make_frame("car-a", 2))
    registry.ingest(make_frame("car-c", 1))

    snapshot = registry.snapshot()
    assert [vehicle.frame.vehicle_id for vehicle in snapshot.vehicles] == ["car-a", "car-c"]
    assert next(v for v in snapshot.vehicles if v.frame.vehicle_id == "car-a").frame.sequence == 2
    assert snapshot.event_count == 2
    assert snapshot.qnx_execution is False


@pytest.mark.parametrize("sequence", [1, 2])
def test_registry_rejects_duplicate_or_out_of_order_sequence(sequence: int) -> None:
    registry = InMemoryTelemetryRegistry(MockSafetyEngineAdapter())
    registry.ingest(make_frame("car-a", 2))

    with pytest.raises(TelemetrySequenceConflict):
        registry.ingest(make_frame("car-a", sequence))
