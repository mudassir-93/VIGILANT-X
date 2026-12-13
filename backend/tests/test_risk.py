from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from vigilant_x.qnx_adapter import MockSafetyEngineAdapter
from vigilant_x.schemas import SensorFrame


def make_frame(**overrides: object) -> SensorFrame:
    observed_at = datetime.now(UTC)
    data = {
        "vehicle_id": "test-vehicle",
        "sequence": 1,
        "observed_at": observed_at.isoformat(),
        "gps": {
            "latitude_deg": 33.7,
            "longitude_deg": 73.0,
            "speed_mps": 12.0,
            "course_deg": 180.0,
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
    }
    data.update(overrides)
    return SensorFrame.model_validate(data)


def test_gps_and_imu_produce_advisory_risk_without_controls() -> None:
    assessment = MockSafetyEngineAdapter().assess(make_frame())

    assert assessment.score >= 0.04
    assert any(item.source == "ml_advisory" for item in assessment.evidence)
    assert assessment.advisory_only is True
    assert assessment.direct_vehicle_control is False


def test_hard_lateral_event_raises_risk() -> None:
    frame = make_frame(imu={
        "acceleration_x_mps2": 0.0,
        "acceleration_y_mps2": 9.0,
        "acceleration_z_mps2": 9.8,
        "angular_rate_x_rps": 0.0,
        "angular_rate_y_rps": 0.0,
        "angular_rate_z_rps": 0.0,
        "observed_at": datetime.now(UTC).isoformat(),
    })

    assessment = MockSafetyEngineAdapter().assess(frame)
    assert assessment.score >= 0.75
    assert assessment.level == "high"


def test_vision_is_marked_supplementary() -> None:
    frame = make_frame(vision=[{
        "class_name": "vehicle",
        "confidence": 1.0,
        "range_m": 10,
        "bearing_deg": 0,
        "observed_at": datetime.now(UTC).isoformat(),
    }])

    assessment = MockSafetyEngineAdapter().assess(frame)
    vision = next(item for item in assessment.evidence if item.source == "vision_supplement")
    assert vision.score == 0.35
    assert "supplementary" in vision.explanation


def test_v2v_closing_peer_gets_advisory_collision_score() -> None:
    frame = make_frame(
        gps={
            "latitude_deg": 33.7,
            "longitude_deg": 73.0,
            "speed_mps": 12.0,
            "course_deg": 0.0,
            "accuracy_m": 2.0,
            "observed_at": datetime.now(UTC).isoformat(),
        },
        v2v_peers=[{
            "peer_id": "peer-1",
            "latitude_deg": 33.70009,
            "longitude_deg": 73.0,
            "speed_mps": 0.0,
            "course_deg": 0.0,
            "observed_at": datetime.now(UTC).isoformat(),
            "authenticated": True,
        }],
    )

    assessment = MockSafetyEngineAdapter().assess(frame)
    v2v = next(item for item in assessment.evidence if item.source == "v2v_proximity")
    assert v2v.score > 0
    assert "time-to-contact" in v2v.explanation


def test_v2v_stale_peer_does_not_contribute_risk() -> None:
    frame = make_frame(v2v_peers=[{
        "peer_id": "stale-peer",
        "latitude_deg": 33.70009,
        "longitude_deg": 73.0,
        "speed_mps": 0.0,
        "course_deg": 0.0,
        "observed_at": (datetime.now(UTC) - timedelta(seconds=2)).isoformat(),
        "authenticated": True,
    }])

    assessment = MockSafetyEngineAdapter().assess(frame)
    assert all(item.source != "v2v_proximity" for item in assessment.evidence)


def test_v2v_future_timestamp_does_not_contribute_risk() -> None:
    frame = make_frame(v2v_peers=[{
        "peer_id": "future-peer",
        "latitude_deg": 33.70009,
        "longitude_deg": 73.0,
        "speed_mps": 0.0,
        "course_deg": 0.0,
        "observed_at": (datetime.now(UTC) + timedelta(seconds=2)).isoformat(),
        "authenticated": True,
    }])

    assessment = MockSafetyEngineAdapter().assess(frame)
    assert all(item.source != "v2v_proximity" for item in assessment.evidence)


def test_v2v_crossing_trajectories_with_large_miss_distance_are_not_collision_risk() -> None:
    frame = make_frame(
        gps={
            "latitude_deg": 33.7,
            "longitude_deg": 73.0,
            "speed_mps": 12.0,
            "course_deg": 0.0,
            "accuracy_m": 2.0,
            "observed_at": datetime.now(UTC).isoformat(),
        },
        v2v_peers=[{
            "peer_id": "parallel-offset-peer",
            "latitude_deg": 33.70009,
            "longitude_deg": 73.00010,
            "speed_mps": 10.0,
            "course_deg": 180.0,
            "observed_at": datetime.now(UTC).isoformat(),
            "authenticated": True,
        }],
    )

    assessment = MockSafetyEngineAdapter().assess(frame)
    v2v = next(item for item in assessment.evidence if item.source == "v2v_proximity")
    assert v2v.score == 0.0


def test_stale_gps_marks_quality_evidence_degraded() -> None:
    frame = make_frame(gps={
        "latitude_deg": 33.7,
        "longitude_deg": 73.0,
        "speed_mps": 12.0,
        "course_deg": 180.0,
        "accuracy_m": 2.0,
        "observed_at": (datetime.now(UTC) - timedelta(seconds=2)).isoformat(),
    })

    assessment = MockSafetyEngineAdapter().assess(frame)
    gps = next(item for item in assessment.evidence if item.source == "gps_quality")
    assert gps.score >= 0.8
    assert "stale" in gps.explanation


def test_adaptive_policy_retains_some_prior_risk_without_lowering_raw_risk() -> None:
    adapter = MockSafetyEngineAdapter()
    high = make_frame(sequence=10, imu={
        "acceleration_x_mps2": 0.0,
        "acceleration_y_mps2": 9.0,
        "acceleration_z_mps2": 9.8,
        "angular_rate_x_rps": 0.0,
        "angular_rate_y_rps": 0.0,
        "angular_rate_z_rps": 0.0,
        "observed_at": datetime.now(UTC).isoformat(),
    })
    low = make_frame(sequence=11)

    high_assessment = adapter.assess(high)
    low_assessment = adapter.assess(low)
    temporal = next(item for item in low_assessment.evidence if item.source == "adaptive_temporal_policy")

    assert high_assessment.score >= 0.75
    assert low_assessment.score > 0.04
    assert temporal.score == low_assessment.score


def test_invalid_gps_coordinates_are_rejected() -> None:
    with pytest.raises(ValidationError):
        make_frame(gps={
            "latitude_deg": 91,
            "longitude_deg": 73,
            "speed_mps": 0,
            "course_deg": 0,
            "accuracy_m": 1,
            "observed_at": datetime.now(UTC).isoformat(),
        })


def test_timestamps_without_timezone_are_rejected() -> None:
    with pytest.raises(ValidationError, match="timezone"):
        make_frame(observed_at="2026-12-13T10:00:00")
