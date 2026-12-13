import type { TelemetryAccepted } from "./types";

export function connectTelemetry(
  onMessage: (message: TelemetryAccepted) => void,
  onStatus: (status: "connecting" | "connected" | "disconnected" | "error") => void,
): () => void {
  const scheme = window.location.protocol === "https:" ? "wss" : "ws";
  const socket = new WebSocket(`${scheme}://${window.location.host}/ws/telemetry`);
  onStatus("connecting");
  socket.addEventListener("open", () => onStatus("connected"));
  socket.addEventListener("close", () => onStatus("disconnected"));
  socket.addEventListener("error", () => onStatus("error"));
  socket.addEventListener("message", (event: MessageEvent<string>) => {
    try {
      const parsed: unknown = JSON.parse(event.data);
      if (isTelemetryAccepted(parsed)) onMessage(parsed);
      else onStatus("error");
    } catch {
      onStatus("error");
    }
  });
  return () => socket.close();
}

function isTelemetryAccepted(value: unknown): value is TelemetryAccepted {
  if (typeof value !== "object" || value === null) return false;
  const candidate = value as Partial<TelemetryAccepted>;
  return candidate.status === "accepted" &&
    candidate.adapter_mode === "mock" &&
    typeof candidate.frame === "object" && candidate.frame !== null &&
    typeof candidate.risk === "object" && candidate.risk !== null &&
    candidate.risk.advisory_only === true &&
    candidate.risk.direct_vehicle_control === false;
}
