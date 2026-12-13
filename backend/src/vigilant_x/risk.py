"""Deterministic advisory risk chain with explicit source provenance."""

from datetime import datetime
from math import asin, cos, isfinite, radians, sin, sqrt
from collections import OrderedDict, deque
from typing import Deque, Protocol

from vigilant_x.schemas import (
    RiskAssessment,
    RiskEvidence,
    RiskLevel,
    SensorFrame,
)
from vigilant_x.ml import MachineLearningRiskAgent


MAX_V2V_AGE_SECONDS = 1.0
MAX_GPS_AGE_SECONDS = 1.0
MAX_IMU_AGE_SECONDS = 0.25
COLLISION_RADIUS_M = 4.0
TTC_HORIZON_SECONDS = 8.0


class RiskAgent(Protocol):
    name: str

    def assess(self, frame: SensorFrame) -> RiskEvidence | None: ...


class AdaptiveTemporalRiskPolicy:
    """Small bounded advisory history; policy constants are provisional."""

    def __init__(self, max_vehicles: int = 256, history_size: int = 5) -> None:
        self._max_vehicles = max_vehicles
        self._history_size = history_size
        self._history: OrderedDict[str, tuple[int, Deque[float]]] = OrderedDict()

    def adjust(self, frame: SensorFrame, raw_score: float) -> float:
        state = self._history.get(frame.vehicle_id)
        if state is None:
            history: Deque[float] = deque(maxlen=self._history_size)
            last_sequence = -1
        else:
            last_sequence, history = state
            self._history.move_to_end(frame.vehicle_id)
            if frame.sequence <= last_sequence:
                return raw_score

        prior_average = sum(history) / len(history) if history else raw_score
        # Retain a fraction of recent risk while guaranteeing this advisory
        # smoother cannot reduce the current raw evidence score.
        adjusted = max(raw_score, 0.6 * raw_score + 0.4 * prior_average)
        history.append(raw_score)
        self._history[frame.vehicle_id] = (frame.sequence, history)
        self._history.move_to_end(frame.vehicle_id)
        while len(self._history) > self._max_vehicles:
            self._history.popitem(last=False)
        return adjusted


class GpsQualityAgent:
    name = "gps_quality"

    def assess(self, frame: SensorFrame) -> RiskEvidence:
        gps = frame.gps
        if not gps.valid:
            return RiskEvidence(source=self.name, score=0.8, explanation="GPS fix marked invalid")
        age = _age_seconds(frame.observed_at, gps.observed_at)
        if age is None or age < 0.0 or age > MAX_GPS_AGE_SECONDS:
            return RiskEvidence(source=self.name, score=0.8, explanation="GPS fix is stale or has an invalid timestamp")
        score = min(gps.accuracy_m / 50.0, 0.8)
        return RiskEvidence(
            source=self.name,
            score=score,
            explanation=f"GPS horizontal accuracy {gps.accuracy_m:.1f} m",
        )


class ImuDynamicsAgent:
    name = "imu_dynamics"

    def assess(self, frame: SensorFrame) -> RiskEvidence:
        imu = frame.imu
        age = _age_seconds(frame.observed_at, imu.observed_at)
        if not imu.valid or age is None or age < 0.0 or age > MAX_IMU_AGE_SECONDS:
            return RiskEvidence(source=self.name, score=0.8, explanation="IMU sample is invalid or stale")
        lateral = abs(imu.acceleration_y_mps2)
        yaw_rate = abs(imu.angular_rate_z_rps)
        score = min(max(lateral / 12.0, yaw_rate / 2.5), 1.0)
        return RiskEvidence(
            source=self.name,
            score=score,
            explanation=f"lateral acceleration {lateral:.2f} m/s²; yaw rate {yaw_rate:.2f} rad/s",
        )


class V2VProximityAgent:
    name = "v2v_proximity"

    def assess(self, frame: SensorFrame) -> RiskEvidence | None:
        peers = []
        for peer in frame.v2v_peers:
            if not peer.authenticated:
                continue
            age_seconds = _age_seconds(frame.observed_at, peer.observed_at)
            if age_seconds is not None and 0.0 <= age_seconds <= MAX_V2V_AGE_SECONDS:
                peers.append(peer)
        if not peers or not frame.gps.valid:
            return None
        own = frame.gps
        nearest_ttc: float | None = None
        nearest_distance: float | None = None
        closest_approach: float | None = None
        highest_score = 0.0
        for peer in peers:
            distance = _distance_m(
                own.latitude_deg,
                own.longitude_deg,
                peer.latitude_deg,
                peer.longitude_deg,
            )
            ttc, miss_distance = _collision_entry_metrics(
                own.speed_mps,
                own.course_deg,
                peer.speed_mps,
                peer.course_deg,
                own.latitude_deg,
                own.longitude_deg,
                peer.latitude_deg,
                peer.longitude_deg,
                COLLISION_RADIUS_M,
            )
            nearest_distance = distance if nearest_distance is None else min(nearest_distance, distance)
            if ttc is None or ttc > TTC_HORIZON_SECONDS:
                continue
            if nearest_ttc is None or ttc < nearest_ttc:
                nearest_ttc = ttc
                closest_approach = miss_distance
            highest_score = max(highest_score, max(0.0, min(1.0, 1.0 - ttc / TTC_HORIZON_SECONDS)))
        return RiskEvidence(
            source=self.name,
            score=highest_score,
            explanation=(
                f"{len(peers)} authenticated peer(s); estimated closest time-to-contact "
                f"{nearest_ttc:.1f} s" if nearest_ttc is not None else
                f"{len(peers)} authenticated fresh peer(s); no collision trajectory within {TTC_HORIZON_SECONDS:.0f} s"
            ),
            time_to_collision_s=nearest_ttc,
            distance_m=nearest_distance,
            closest_approach_m=closest_approach,
        )


class VisionSupplementAgent:
    name = "vision_supplement"

    def assess(self, frame: SensorFrame) -> RiskEvidence | None:
        if not frame.vision:
            return None
        strongest = max(item.confidence for item in frame.vision)
        # Supplementary evidence is capped and cannot lower other evidence.
        score = min(strongest * 0.35, 0.35)
        return RiskEvidence(
            source=self.name,
            score=score,
            explanation=f"{len(frame.vision)} vision observation(s); supplementary only",
        )


class AdvisoryRiskEngine:
    """Runs a reviewable ordered evidence chain; it never emits control actions."""

    def __init__(
        self,
        agents: list[RiskAgent] | None = None,
        adaptive_policy: AdaptiveTemporalRiskPolicy | None = None,
    ) -> None:
        self._agents = agents or [
            GpsQualityAgent(),
            ImuDynamicsAgent(),
            V2VProximityAgent(),
            VisionSupplementAgent(),
            MachineLearningRiskAgent(),
        ]
        self._adaptive_policy = adaptive_policy or AdaptiveTemporalRiskPolicy()

    def assess(self, frame: SensorFrame) -> RiskAssessment:
        evidence = [item for agent in self._agents if (item := agent.assess(frame)) is not None]
        raw_score = max((item.score for item in evidence), default=0.0)
        score = self._adaptive_policy.adjust(frame, raw_score)
        if score > raw_score:
            evidence.append(RiskEvidence(
                source="adaptive_temporal_policy",
                score=score,
                explanation="bounded five-frame advisory smoothing; provisional policy",
            ))
        level = (
            RiskLevel.HIGH if score >= 0.75 else
            RiskLevel.ELEVATED if score >= 0.5 else
            RiskLevel.GUARDED if score >= 0.25 else
            RiskLevel.LOW
        )
        valid_sources = int(frame.gps.valid) + int(frame.imu.valid)
        confidence = valid_sources / 2.0
        return RiskAssessment(
            vehicle_id=frame.vehicle_id,
            sequence=frame.sequence,
            level=level,
            score=score,
            confidence=confidence,
            evidence=evidence,
        )


def _distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Haversine distance used for advisory simulation; not a safety function."""
    earth_radius_m = 6_371_000.0
    phi1, phi2 = radians(lat1), radians(lat2)
    d_phi = radians(lat2 - lat1)
    d_lambda = radians(lon2 - lon1)
    hav = sin(d_phi / 2) ** 2 + cos(phi1) * cos(phi2) * sin(d_lambda / 2) ** 2
    return 2 * earth_radius_m * asin(sqrt(min(1.0, hav)))


def _age_seconds(reference: datetime, observed: datetime) -> float | None:
    try:
        return (reference - observed).total_seconds()
    except (TypeError, AttributeError):
        return None


def _collision_entry_metrics(
    own_speed_mps: float,
    own_course_deg: float,
    peer_speed_mps: float,
    peer_course_deg: float,
    own_lat_deg: float,
    own_lon_deg: float,
    peer_lat_deg: float,
    peer_lon_deg: float,
    collision_radius_m: float,
) -> tuple[float | None, float]:
    """Return first collision-radius entry time and CPA miss distance for advisory use."""
    mean_lat = radians((own_lat_deg + peer_lat_deg) / 2)
    position_east = radians(peer_lon_deg - own_lon_deg) * 6_371_000.0 * cos(mean_lat)
    position_north = radians(peer_lat_deg - own_lat_deg) * 6_371_000.0
    own_east = own_speed_mps * sin(radians(own_course_deg))
    own_north = own_speed_mps * cos(radians(own_course_deg))
    peer_east = peer_speed_mps * sin(radians(peer_course_deg))
    peer_north = peer_speed_mps * cos(radians(peer_course_deg))
    velocity_east = peer_east - own_east
    velocity_north = peer_north - own_north
    distance_squared = position_east**2 + position_north**2
    radius_squared = collision_radius_m**2
    if distance_squared <= radius_squared:
        return 0.0, sqrt(distance_squared)

    velocity_squared = velocity_east**2 + velocity_north**2
    if velocity_squared < 1e-8:
        return None, sqrt(distance_squared)
    position_velocity = position_east * velocity_east + position_north * velocity_north
    closest_time = -position_velocity / velocity_squared
    if closest_time < 0.0:
        return None, sqrt(distance_squared)
    miss_east = position_east + velocity_east * closest_time
    miss_north = position_north + velocity_north * closest_time
    miss_distance = sqrt(miss_east**2 + miss_north**2)
    if not isfinite(miss_distance) or miss_distance > collision_radius_m:
        return None, miss_distance

    discriminant = position_velocity**2 - velocity_squared * (distance_squared - radius_squared)
    if discriminant < 0.0:
        return None, miss_distance
    entry_time = (-position_velocity - sqrt(discriminant)) / velocity_squared
    if entry_time < 0.0 or not isfinite(entry_time):
        return None, miss_distance
    return entry_time, miss_distance
