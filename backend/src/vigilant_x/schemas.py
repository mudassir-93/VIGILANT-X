"""Versioned API models for sensor and vehicle telemetry."""

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _require_timezone(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamp must include a timezone")
    return value


class RiskLevel(StrEnum):
    LOW = "low"
    GUARDED = "guarded"
    ELEVATED = "elevated"
    HIGH = "high"


AdapterMode = Literal["mock", "qnx"]


class GpsFix(BaseModel):
    model_config = ConfigDict(extra="forbid")

    latitude_deg: float = Field(ge=-90, le=90)
    longitude_deg: float = Field(ge=-180, le=180)
    speed_mps: float = Field(ge=0, le=150)
    course_deg: float = Field(ge=0, lt=360)
    accuracy_m: float = Field(ge=0, le=1000)
    observed_at: datetime
    valid: bool = True

    _timezone_required = field_validator("observed_at")(_require_timezone)


class ImuSample(BaseModel):
    model_config = ConfigDict(extra="forbid")

    acceleration_x_mps2: float = Field(ge=-200, le=200)
    acceleration_y_mps2: float = Field(ge=-200, le=200)
    acceleration_z_mps2: float = Field(ge=-200, le=200)
    angular_rate_x_rps: float = Field(ge=-50, le=50)
    angular_rate_y_rps: float = Field(ge=-50, le=50)
    angular_rate_z_rps: float = Field(ge=-50, le=50)
    observed_at: datetime
    valid: bool = True

    _timezone_required = field_validator("observed_at")(_require_timezone)


class VisionObservation(BaseModel):
    """Supplementary perception evidence; never authoritative alone."""

    model_config = ConfigDict(extra="forbid")

    class_name: str = Field(min_length=1, max_length=64)
    confidence: float = Field(ge=0, le=1)
    range_m: float | None = Field(default=None, ge=0, le=1000)
    bearing_deg: float | None = Field(default=None, ge=-180, le=180)
    observed_at: datetime

    _timezone_required = field_validator("observed_at")(_require_timezone)


class V2VPeer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    peer_id: str = Field(min_length=1, max_length=128)
    latitude_deg: float = Field(ge=-90, le=90)
    longitude_deg: float = Field(ge=-180, le=180)
    speed_mps: float = Field(ge=0, le=150)
    course_deg: float = Field(ge=0, lt=360)
    observed_at: datetime
    authenticated: bool

    _timezone_required = field_validator("observed_at")(_require_timezone)


class SensorFrame(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["1.0"] = "1.0"
    vehicle_id: str = Field(min_length=1, max_length=128)
    sequence: int = Field(ge=0)
    observed_at: datetime
    gps: GpsFix
    imu: ImuSample
    vision: list[VisionObservation] = Field(default_factory=list, max_length=64)
    v2v_peers: list[V2VPeer] = Field(default_factory=list, max_length=128)

    _timezone_required = field_validator("observed_at")(_require_timezone)


class RiskEvidence(BaseModel):
    source: str
    score: float = Field(ge=0, le=1)
    explanation: str = Field(max_length=256)
    time_to_collision_s: float | None = Field(default=None, ge=0, le=3600)
    distance_m: float | None = Field(default=None, ge=0, le=100_000)
    closest_approach_m: float | None = Field(default=None, ge=0, le=100_000)
    time_to_collision_s: float | None = Field(default=None, ge=0, le=3600)
    distance_m: float | None = Field(default=None, ge=0, le=100_000)
    closest_approach_m: float | None = Field(default=None, ge=0, le=100_000)


class RiskAssessment(BaseModel):
    vehicle_id: str
    sequence: int
    level: RiskLevel
    score: float = Field(ge=0, le=1)
    confidence: float = Field(ge=0, le=1)
    evidence: list[RiskEvidence]
    advisory_only: Literal[True] = True
    direct_vehicle_control: Literal[False] = False


class TelemetryAccepted(BaseModel):
    status: Literal["accepted"] = "accepted"
    adapter_mode: AdapterMode = "mock"
    qnx_execution: bool = False
    frame: SensorFrame
    risk: RiskAssessment


class TelemetryEventSummary(BaseModel):
    vehicle_id: str
    sequence: int
    observed_at: datetime
    risk_level: RiskLevel
    risk_score: float = Field(ge=0, le=1)
    time_to_collision_s: float | None = Field(default=None, ge=0, le=3600)


class FleetSnapshot(BaseModel):
    type: Literal["fleet_snapshot"] = "fleet_snapshot"
    adapter_mode: AdapterMode = "mock"
    qnx_execution: bool = False
    vehicles: list[TelemetryAccepted] = Field(max_length=64)
    recent_events: list[TelemetryEventSummary] = Field(max_length=16)
    event_count: int = Field(ge=0)
