import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "./App";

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
  afterEach(() => { vi.unstubAllGlobals(); });

  it("shows telemetry state and advisory safety boundary", () => {
    vi.stubGlobal("WebSocket", FakeWebSocket);
    render(<App />);

    expect(screen.getByRole("heading", { name: "Command center" })).toBeInTheDocument();
    expect(screen.getByText("Mock adapter")).toBeInTheDocument();
    expect(screen.getByText(/does not directly control vehicle brakes or steering/)).toBeInTheDocument();

    FakeWebSocket.instance.emit("open");
    expect(screen.getByRole("status")).toHaveTextContent("Telemetry connected");
  });
});
