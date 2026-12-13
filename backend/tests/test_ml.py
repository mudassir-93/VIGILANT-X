from datetime import UTC, datetime

from vigilant_x.ml import LogisticRiskModel, train_synthetic_model
from vigilant_x.schemas import SensorFrame


def make_frame(*, lateral_acceleration: float, gps_accuracy: float) -> SensorFrame:
    observed_at = datetime.now(UTC)
    return SensorFrame.model_validate({
        "vehicle_id": "ml-test",
        "sequence": 1,
        "observed_at": observed_at.isoformat(),
        "gps": {
            "latitude_deg": 33.7,
            "longitude_deg": 73.0,
            "speed_mps": 0.0,
            "course_deg": 0.0,
            "accuracy_m": gps_accuracy,
            "observed_at": observed_at.isoformat(),
        },
        "imu": {
            "acceleration_x_mps2": 0.0,
            "acceleration_y_mps2": lateral_acceleration,
            "acceleration_z_mps2": 9.8,
            "angular_rate_x_rps": 0.0,
            "angular_rate_y_rps": 0.0,
            "angular_rate_z_rps": 0.0,
            "observed_at": observed_at.isoformat(),
        },
    })


def test_synthetic_model_training_is_reproducible_and_evaluated() -> None:
    first = train_synthetic_model()
    second = train_synthetic_model()

    assert first == second
    assert first["validation_accuracy"] >= 0.85
    assert 0.0 <= first["validation_brier_score"] <= 0.25
    assert first["training_samples"] > first["validation_samples"]


def test_model_produces_bounded_advisory_predictions() -> None:
    artifact = train_synthetic_model()
    model = LogisticRiskModel.from_artifact(artifact)

    safe = model.predict(make_frame(lateral_acceleration=0.0, gps_accuracy=2.0))
    risky = model.predict(make_frame(lateral_acceleration=10.0, gps_accuracy=40.0))

    assert safe is not None and risky is not None
    assert 0.0 <= safe.score < risky.score <= 1.0
    assert safe.model_id.startswith("synthetic-logistic-")
    assert 0.0 <= risky.confidence <= 1.0
