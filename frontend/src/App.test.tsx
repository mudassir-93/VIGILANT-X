import { act, render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";
import { connectTelemetry } from "./telemetry";

class FakeWebSocket extends EventTarget {
  static instance: FakeWebSocket;
  readyState = 0;
  constructor(public url: string) { super(); FakeWebSocket.instance = this; }
  close() { this.readyState = 3; this.dispatchEvent(new Event("close")); }
  send() {}
  emit(type: string, data?: string) {
    const event = type === "message" ? new MessageEvent(type, { data }) : new Event(type);
    this.dispatchEvent(event);
  }
}

describe("command center", () => {
  afterEach(() => { vi.unstubAllGlobals(); vi.useRealTimers(); });

  it("shows telemetry state and advisory safety boundary", async () => {
    vi.stubGlobal("WebSocket", FakeWebSocket);
    render(<App />);

    expect(screen.getByRole("heading", { name: "Command center" })).toBeInTheDocument();
    expect(screen.getByText("Safety boundary")).toBeInTheDocument();
    expect(screen.getByText(/never commands braking or steering/)).toBeInTheDocument();

    act(() => { FakeWebSocket.instance.emit("open"); });
    await waitFor(() => expect(screen.getByRole("status")).toHaveTextContent("Telemetry connected"));

    const observedAt = "2026-12-13T10:00:00Z";
    act(() => { FakeWebSocket.instance.emit("message", JSON.stringify({
      type: "fleet_snapshot",
      adapter_mode: "mock",
      qnx_execution: false,
      event_count: 2,
      recent_events: [{
        vehicle_id: "VX-101", sequence: 2, observed_at: observedAt,
        risk_level: "high", risk_score: 0.81, time_to_collision_s: 1.52,
      }],
      vehicles: [{
        status: "accepted",
        adapter_mode: "mock",
        qnx_execution: false,
        frame: {
          schema_version: "1.0",
          vehicle_id: "VX-101",
          sequence: 2,
          observed_at: observedAt,
          gps: {
            latitude_deg: 33.7, longitude_deg: 73.0, speed_mps: 12, course_deg: 0,
            accuracy_m: 2, observed_at: observedAt, valid: true,
          },
          imu: {
            acceleration_x_mps2: 0, acceleration_y_mps2: 1, acceleration_z_mps2: 9.8,
            angular_rate_x_rps: 0, angular_rate_y_rps: 0, angular_rate_z_rps: 0,
            observed_at: observedAt, valid: true,
          },
          vision: [],
          v2v_peers: [{
            peer_id: "VX-202", latitude_deg: 33.7002, longitude_deg: 73.0,
            speed_mps: 0, course_deg: 0, observed_at: observedAt, authenticated: true,
          }],
        },
        risk: {
          vehicle_id: "VX-101", sequence: 2, level: "high", score: 0.81, confidence: 1,
          evidence: [{
            source: "v2v_proximity", score: 0.81, explanation: "collision trajectory",
            time_to_collision_s: 1.52, distance_m: 18, closest_approach_m: 0,
          }],
          advisory_only: true, direct_vehicle_control: false,
        },
      }],
    })); });
    expect(await screen.findAllByText("VX-101")).toHaveLength(2);
    expect(screen.getAllByText("TTC 1.52 s")).toHaveLength(2);
    expect(screen.getByText("1 trusted peers")).toBeInTheDocument();
    expect(screen.getByText("Not active")).toBeInTheDocument();
    expect(screen.getByText("Recent telemetry events")).toBeInTheDocument();
  });

  it("reconnects telemetry after a disconnect", () => {
    vi.useFakeTimers();
    vi.stubGlobal("WebSocket", FakeWebSocket);
    const statuses: string[] = [];
    const stop = connectTelemetry(() => undefined, (status) => statuses.push(status));
    const firstSocket = FakeWebSocket.instance;

    firstSocket.emit("close");
    expect(statuses).toContain("disconnected");
    vi.advanceTimersByTime(500);
    expect(FakeWebSocket.instance).not.toBe(firstSocket);

    stop();
  });
});
