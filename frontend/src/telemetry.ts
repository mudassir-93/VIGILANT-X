import type { FleetSnapshot } from "./types";

export function connectTelemetry(
  onMessage: (message: FleetSnapshot) => void,
  onStatus: (status: "connecting" | "connected" | "disconnected" | "error") => void,
): () => void {
  const scheme = window.location.protocol === "https:" ? "wss" : "ws";
  const url = `${scheme}://${window.location.host}/ws/telemetry`;
  let socket: WebSocket | null = null;
  let reconnectTimer: number | undefined;
  let attempts = 0;
  let stopped = false;

  const scheduleReconnect = () => {
    if (stopped || reconnectTimer !== undefined) return;
    onStatus("disconnected");
    const delay = Math.min(500 * (2 ** attempts), 15_000);
    attempts = Math.min(attempts + 1, 5);
    reconnectTimer = window.setTimeout(() => {
      reconnectTimer = undefined;
      openSocket();
    }, delay);
  };

  const openSocket = () => {
    if (stopped) return;
    onStatus("connecting");
    const current = new WebSocket(url);
    socket = current;
    current.addEventListener("open", () => {
      if (socket !== current) return;
      attempts = 0;
      onStatus("connected");
    });
    current.addEventListener("close", () => {
      if (socket === current) socket = null;
      scheduleReconnect();
    });
    current.addEventListener("error", () => {
      if (socket !== current) return;
      onStatus("error");
      current.close();
    });
    current.addEventListener("message", (event: MessageEvent<string>) => {
      if (socket !== current) return;
      try {
        const parsed: unknown = JSON.parse(event.data);
        if (isFleetSnapshot(parsed)) onMessage(parsed);
        else onStatus("error");
      } catch {
        onStatus("error");
      }
    });
  };

  openSocket();
  return () => {
    stopped = true;
    if (reconnectTimer !== undefined) window.clearTimeout(reconnectTimer);
    socket?.close();
    socket = null;
  };
}

function isFleetSnapshot(value: unknown): value is FleetSnapshot {
  if (typeof value !== "object" || value === null) return false;
  const candidate = value as Partial<FleetSnapshot>;
  const runtimeModeIsValid = candidate.adapter_mode === "mock" || candidate.adapter_mode === "qnx";
  return candidate.type === "fleet_snapshot" &&
    runtimeModeIsValid && typeof candidate.qnx_execution === "boolean" &&
    (candidate.adapter_mode === "qnx" ? candidate.qnx_execution : !candidate.qnx_execution) &&
    Array.isArray(candidate.vehicles) && candidate.vehicles.length <= 64 &&
    Array.isArray(candidate.recent_events) && candidate.recent_events.length <= 16 &&
    Number.isInteger(candidate.event_count) && (candidate.event_count ?? -1) >= 0 &&
    candidate.vehicles.every((item) => isRecord(item) &&
      item.status === "accepted" &&
      (item.adapter_mode === "mock" || item.adapter_mode === "qnx") &&
      typeof item.qnx_execution === "boolean" &&
      (item.adapter_mode === "qnx" ? item.qnx_execution : !item.qnx_execution) &&
      isRecord(item.frame) && typeof item.frame.vehicle_id === "string" &&
      Number.isInteger(item.frame.sequence) && isRecord(item.frame.gps) &&
      isRecord(item.frame.imu) && Array.isArray(item.frame.v2v_peers) &&
      isRecord(item.risk) && typeof item.risk.score === "number" &&
      typeof item.risk.confidence === "number" && Array.isArray(item.risk.evidence) &&
      item.risk.advisory_only === true && item.risk.direct_vehicle_control === false);
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
