"""Bounded in-memory telemetry registry for local simulation and dashboard work."""

from collections import OrderedDict, deque
import asyncio

from vigilant_x.qnx_adapter import SafetyEngineAdapter
from vigilant_x.schemas import (
    FleetSnapshot,
    SensorFrame,
    TelemetryAccepted,
    TelemetryEventSummary,
)


class TelemetrySequenceConflict(ValueError):
    """Raised when a vehicle frame repeats or goes backward in sequence."""


class TelemetryBroadcaster:
    """Fan out latest-state snapshots through bounded per-client queues."""

    def __init__(self, queue_size: int = 8) -> None:
        if queue_size < 1:
            raise ValueError("queue_size must be positive")
        self._queue_size = queue_size
        self._subscribers: set[asyncio.Queue[FleetSnapshot]] = set()
        self.dropped_snapshots = 0

    def subscribe(self, initial: FleetSnapshot) -> asyncio.Queue[FleetSnapshot]:
        queue: asyncio.Queue[FleetSnapshot] = asyncio.Queue(maxsize=self._queue_size)
        queue.put_nowait(initial)
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue[FleetSnapshot]) -> None:
        self._subscribers.discard(queue)

    def broadcast(self, snapshot: FleetSnapshot) -> None:
        for queue in tuple(self._subscribers):
            if queue.full():
                while not queue.empty():
                    queue.get_nowait()
                self.dropped_snapshots += 1
            queue.put_nowait(snapshot)

    @property
    def subscriber_count(self) -> int:
        return len(self._subscribers)


class InMemoryTelemetryRegistry:
    """Retain a bounded latest-state view and recent event window.

    This adapter is process-local and intentionally volatile. It is appropriate
    for the reproducible demo, not durable storage or a production deployment.
    """

    def __init__(
        self,
        engine: SafetyEngineAdapter,
        *,
        max_vehicles: int = 64,
        event_history: int = 256,
    ) -> None:
        if max_vehicles < 1 or event_history < 1:
            raise ValueError("registry bounds must be positive")
        self._engine = engine
        self._vehicles: OrderedDict[str, TelemetryAccepted] = OrderedDict()
        self._events: deque[TelemetryAccepted] = deque(maxlen=event_history)
        self._max_vehicles = max_vehicles

    def ingest(self, frame: SensorFrame) -> TelemetryAccepted:
        previous = self._vehicles.get(frame.vehicle_id)
        if previous is not None and frame.sequence <= previous.frame.sequence:
            raise TelemetrySequenceConflict("sequence must increase for each vehicle")

        accepted = TelemetryAccepted(
            adapter_mode=self._engine.mode,
            qnx_execution=self._engine.qnx_execution,
            frame=frame,
            risk=self._engine.assess(frame),
        )
        self._vehicles[frame.vehicle_id] = accepted
        self._vehicles.move_to_end(frame.vehicle_id)
        while len(self._vehicles) > self._max_vehicles:
            self._vehicles.popitem(last=False)
        self._events.append(accepted)
        return accepted

    def snapshot(self) -> FleetSnapshot:
        return FleetSnapshot(
            adapter_mode=self._engine.mode,
            qnx_execution=self._engine.qnx_execution,
            vehicles=list(self._vehicles.values()),
            recent_events=[self._summary(event) for event in list(self._events)[-16:]],
            event_count=len(self._events),
        )

    def recent_events(self, limit: int = 50) -> list[TelemetryAccepted]:
        if not 1 <= limit <= self._events.maxlen:
            raise ValueError("event limit is outside the retained history")
        return list(self._events)[-limit:]

    @staticmethod
    def _summary(event: TelemetryAccepted) -> TelemetryEventSummary:
        ttc_values = [
            item.time_to_collision_s
            for item in event.risk.evidence
            if item.time_to_collision_s is not None
        ]
        return TelemetryEventSummary(
            vehicle_id=event.frame.vehicle_id,
            sequence=event.frame.sequence,
            observed_at=event.frame.observed_at,
            risk_level=event.risk.level,
            risk_score=event.risk.score,
            time_to_collision_s=min(ttc_values) if ttc_values else None,
        )
