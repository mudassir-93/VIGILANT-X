"""FastAPI entry point for VIGILANT-X telemetry and advisory risk."""

import asyncio
import json
from contextlib import suppress

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from vigilant_x.qnx_adapter import MockSafetyEngineAdapter, SafetyEngineAdapter
from vigilant_x.schemas import FleetSnapshot, SensorFrame, TelemetryAccepted
from vigilant_x.telemetry import (
    InMemoryTelemetryRegistry,
    TelemetryBroadcaster,
    TelemetrySequenceConflict,
)


def create_app(adapter: SafetyEngineAdapter | None = None) -> FastAPI:
    engine = adapter or MockSafetyEngineAdapter()
    app = FastAPI(title="VIGILANT-X API", version="0.1.0")
    registry = InMemoryTelemetryRegistry(engine)
    broadcaster = TelemetryBroadcaster()
    app.state.safety_engine_adapter = engine
    app.state.telemetry_registry = registry
    app.state.telemetry_broadcaster = broadcaster

    @app.get("/api/v1/health")
    async def health() -> dict[str, str | bool | int]:
        return {
            "status": "ok",
            "qnx_execution": engine.qnx_execution,
            "adapter_mode": engine.mode,
            "vehicle_count": len(registry.snapshot().vehicles),
            "telemetry_clients": broadcaster.subscriber_count,
        }

    @app.post("/api/v1/telemetry", response_model=TelemetryAccepted)
    async def ingest_telemetry(frame: SensorFrame) -> TelemetryAccepted:
        try:
            accepted = registry.ingest(frame)
        except TelemetrySequenceConflict as error:
            raise HTTPException(status_code=409, detail=str(error)) from error
        broadcaster.broadcast(registry.snapshot())
        return accepted

    @app.get("/api/v1/vehicles", response_model=FleetSnapshot)
    async def get_fleet() -> FleetSnapshot:
        return registry.snapshot()

    @app.get("/api/v1/events", response_model=list[TelemetryAccepted])
    async def get_events(limit: int = Query(default=50, ge=1, le=256)) -> list[TelemetryAccepted]:
        return registry.recent_events(limit)

    async def send_snapshots(socket: WebSocket, queue: asyncio.Queue[FleetSnapshot]) -> None:
        while True:
            snapshot = await queue.get()
            await socket.send_json(snapshot.model_dump(mode="json"))

    @app.websocket("/ws/telemetry")
    async def telemetry_socket(socket: WebSocket) -> None:
        await socket.accept()
        queue = broadcaster.subscribe(registry.snapshot())
        sender = asyncio.create_task(send_snapshots(socket, queue))
        try:
            while True:
                raw = await socket.receive_text()
                if len(raw.encode("utf-8")) > 65_536:
                    await socket.close(code=1009, reason="Telemetry frame too large")
                    return
                try:
                    frame = SensorFrame.model_validate(json.loads(raw))
                except (json.JSONDecodeError, ValidationError):
                    await socket.close(code=1003, reason="Invalid telemetry frame")
                    return
                try:
                    registry.ingest(frame)
                except TelemetrySequenceConflict:
                    await socket.close(code=1008, reason="Telemetry sequence rejected")
                    return
                broadcaster.broadcast(registry.snapshot())
        except WebSocketDisconnect:
            return
        finally:
            broadcaster.unsubscribe(queue)
            sender.cancel()
            with suppress(asyncio.CancelledError, WebSocketDisconnect, RuntimeError):
                await sender

    return app


app = create_app()
