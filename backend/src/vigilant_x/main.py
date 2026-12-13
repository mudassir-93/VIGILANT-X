"""FastAPI entry point for VIGILANT-X telemetry and advisory risk."""

import json

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from vigilant_x.qnx_adapter import MockSafetyEngineAdapter, SafetyEngineAdapter
from vigilant_x.schemas import SensorFrame, TelemetryAccepted


def create_app(adapter: SafetyEngineAdapter | None = None) -> FastAPI:
    engine = adapter or MockSafetyEngineAdapter()
    app = FastAPI(title="VIGILANT-X API", version="0.1.0")
    app.state.safety_engine_adapter = engine

    @app.get("/api/v1/health")
    async def health() -> dict[str, str | bool]:
        return {"status": "ok", "qnx_execution": False, "adapter_mode": engine.mode}

    @app.post("/api/v1/telemetry", response_model=TelemetryAccepted)
    async def ingest_telemetry(frame: SensorFrame) -> TelemetryAccepted:
        return TelemetryAccepted(
            adapter_mode=engine.mode,
            frame=frame,
            risk=engine.assess(frame),
        )

    @app.websocket("/ws/telemetry")
    async def telemetry_socket(socket: WebSocket) -> None:
        await socket.accept()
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
                response = TelemetryAccepted(
                    adapter_mode=engine.mode,
                    frame=frame,
                    risk=engine.assess(frame),
                )
                await socket.send_json(response.model_dump(mode="json"))
        except WebSocketDisconnect:
            return

    return app


app = create_app()
