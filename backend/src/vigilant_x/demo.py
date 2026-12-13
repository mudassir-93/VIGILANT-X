"""Deterministic two-vehicle intersection scenario for local demonstration."""

from datetime import UTC, datetime
from math import cos, radians

from vigilant_x.schemas import GpsFix, ImuSample, SensorFrame, V2VPeer

EARTH_METERS_PER_DEGREE = 111_195.0
SCENARIO_STEPS = 9
SCENARIO_INTERVAL_SECONDS = 0.5


def generate_crossing_frames(
    tick: int,
    observed_at: datetime | None = None,
) -> tuple[SensorFrame, SensorFrame]:
    """Return northbound/eastbound frames whose paths converge at an intersection.

    Coordinates and timing are synthetic. The scenario demonstrates software
    behavior only and is not a calibrated road model.
    """
    if not 0 <= tick < SCENARIO_STEPS:
        raise ValueError(f"tick must be between 0 and {SCENARIO_STEPS - 1}")
    timestamp = observed_at or datetime.now(UTC)
    if timestamp.tzinfo is None or timestamp.utcoffset() is None:
        raise ValueError("observed_at must include a timezone")

    elapsed = tick * SCENARIO_INTERVAL_SECONDS
    latitude_origin = 33.7
    longitude_origin = 73.0
    meters_per_longitude_degree = EARTH_METERS_PER_DEGREE * cos(radians(latitude_origin))

    north_state = (
        latitude_origin + (-40.0 + 10.0 * elapsed) / EARTH_METERS_PER_DEGREE,
        longitude_origin,
        10.0,
        0.0,
        "VX-NORTH",
        "VX-EAST",
    )
    east_state = (
        latitude_origin,
        longitude_origin + (-35.0 + 8.0 * elapsed) / meters_per_longitude_degree,
        8.0,
        90.0,
        "VX-EAST",
        "VX-NORTH",
    )

    north_frame = _frame(tick, timestamp, north_state, east_state)
    east_frame = _frame(tick, timestamp, east_state, north_state)
    return north_frame, east_frame


def _frame(
    tick: int,
    timestamp: datetime,
    own: tuple[float, float, float, float, str, str],
    peer: tuple[float, float, float, float, str, str],
) -> SensorFrame:
    latitude, longitude, speed, course, vehicle_id, peer_id = own
    peer_latitude, peer_longitude, peer_speed, peer_course, _, _ = peer
    return SensorFrame(
        vehicle_id=vehicle_id,
        sequence=tick + 1,
        observed_at=timestamp,
        gps=GpsFix(
            latitude_deg=latitude,
            longitude_deg=longitude,
            speed_mps=speed,
            course_deg=course,
            accuracy_m=2.0,
            observed_at=timestamp,
            valid=True,
        ),
        imu=ImuSample(
            acceleration_x_mps2=0.0,
            acceleration_y_mps2=0.0,
            acceleration_z_mps2=9.80665,
            angular_rate_x_rps=0.0,
            angular_rate_y_rps=0.0,
            angular_rate_z_rps=0.0,
            observed_at=timestamp,
            valid=True,
        ),
        v2v_peers=[V2VPeer(
            peer_id=peer_id,
            latitude_deg=peer_latitude,
            longitude_deg=peer_longitude,
            speed_mps=peer_speed,
            course_deg=peer_course,
            observed_at=timestamp,
            authenticated=True,
        )],
    )
