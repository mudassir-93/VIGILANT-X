import { useEffect, useState } from "react";
import { connectTelemetry } from "./telemetry";
import type { FleetSnapshot, RiskEvidence, RiskLevel, TelemetryAccepted } from "./types";

const riskLabel: Record<RiskLevel, string> = {
  low: "Low",
  guarded: "Guarded",
  elevated: "Elevated",
  high: "High",
};

function directionLabel(degrees: number): string {
  const points = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"];
  return `${points[Math.round(degrees / 45) % points.length]} · ${degrees.toFixed(0)}°`;
}

function timeToCollision(evidence: RiskEvidence[]): number | null {
  const values = evidence.flatMap((item) =>
    typeof item.time_to_collision_s === "number" ? [item.time_to_collision_s] : [],
  );
  return values.length ? Math.min(...values) : null;
}

function relativeAge(frameTime: string, sampleTime: string): string {
  const age = (Date.parse(frameTime) - Date.parse(sampleTime)) / 1000;
  if (!Number.isFinite(age) || age < 0) return "time uncertain";
  return `${age.toFixed(2)} s old`;
}

function VehicleRow({ item }: { item: TelemetryAccepted }) {
  const { frame, risk } = item;
  const ttc = timeToCollision(risk.evidence);
  const peerRisk = risk.evidence.find((entry) => entry.source === "v2v_proximity");
  return (
    <tr>
      <th scope="row">
        <span className="vehicle-id">{frame.vehicle_id}</span>
        <span className="vehicle-sequence">Frame {frame.sequence}</span>
      </th>
      <td>
        <span>{frame.gps.speed_mps.toFixed(1)} m/s · {directionLabel(frame.gps.course_deg)}</span>
        <span className="cell-note">{frame.gps.latitude_deg.toFixed(5)}, {frame.gps.longitude_deg.toFixed(5)}</span>
      </td>
      <td>
        <span>{frame.gps.valid ? "GPS valid" : "GPS invalid"} · {frame.gps.accuracy_m.toFixed(1)} m</span>
        <span className="cell-note">GPS {relativeAge(frame.observed_at, frame.gps.observed_at)}</span>
      </td>
      <td>
        <span>{frame.imu.valid ? "IMU valid" : "IMU invalid"} · {frame.imu.acceleration_y_mps2.toFixed(1)} m/s² lateral</span>
        <span className="cell-note">IMU {relativeAge(frame.observed_at, frame.imu.observed_at)}</span>
      </td>
      <td>
        <span>{frame.v2v_peers.filter((peer) => peer.authenticated).length} trusted peers</span>
        <span className="cell-note">{peerRisk?.distance_m != null ? `${peerRisk.distance_m.toFixed(1)} m nearest` : "No fresh trusted peer"}</span>
      </td>
      <td>
        <span className={`risk-pill ${risk.level}`}>{riskLabel[risk.level]} · {(risk.score * 100).toFixed(0)}%</span>
        <span className="cell-note">{ttc == null ? "TTC —" : `TTC ${ttc.toFixed(2)} s`}</span>
      </td>
    </tr>
  );
}

export function App() {
  const [status, setStatus] = useState("connecting");
  const [fleet, setFleet] = useState<FleetSnapshot | null>(null);

  useEffect(() => connectTelemetry(setFleet, setStatus), []);

  const vehicles = fleet?.vehicles ?? [];
  const maxRisk = vehicles.reduce((highest, vehicle) => Math.max(highest, vehicle.risk.score), 0);
  const trustedLinks = vehicles.reduce(
    (count, vehicle) => count + vehicle.frame.v2v_peers.filter((peer) => peer.authenticated).length,
    0,
  );
  const evidence = vehicles.flatMap((vehicle) => vehicle.risk.evidence.map((item) => ({
    ...item,
    vehicleId: vehicle.frame.vehicle_id,
  })));

  return (
    <main>
      <header className="topbar">
        <div className="brand-block">
          <div className="brand-mark" aria-hidden="true">VX</div>
          <div>
            <p className="eyebrow">VIGILANT-X <span>/</span> MOBILITY SAFETY</p>
            <h1>Command center</h1>
          </div>
        </div>
        <div className={`connection ${status}`} role="status" aria-live="polite">
          <span className="status-dot" /> Telemetry {status}
        </div>
      </header>

      <section className="summary-grid" aria-label="Fleet summary">
        <article className="summary-panel"><span className="summary-label">ACTIVE VEHICLES</span><strong>{vehicles.length.toString().padStart(2, "0")}</strong><span className="summary-foot">Latest state per vehicle</span></article>
        <article className="summary-panel"><span className="summary-label">TRUSTED V2V LINKS</span><strong>{trustedLinks.toString().padStart(2, "0")}</strong><span className="summary-foot">Authenticated, fresh reports</span></article>
        <article className="summary-panel"><span className="summary-label">HIGHEST ADVISORY RISK</span><strong className={maxRisk >= 0.75 ? "metric-high" : ""}>{vehicles.length ? `${(maxRisk * 100).toFixed(0)}%` : "—"}</strong><span className="summary-foot">Analysis only · no actuation</span></article>
        <article className="summary-panel"><span className="summary-label">RETAINED TELEMETRY</span><strong>{fleet?.event_count ?? 0}</strong><span className="summary-foot">Bounded in-memory event window</span></article>
      </section>

      <section className="content-grid">
        <article className="panel fleet-panel">
          <div className="panel-heading">
            <div><p className="eyebrow">LIVE MONITORING</p><h2>Vehicle fleet</h2></div>
            <span className="runtime-tag">{fleet?.adapter_mode ?? "mock"} runtime</span>
          </div>
          <div className="table-scroll">
            <table>
              <thead><tr><th scope="col">Vehicle</th><th scope="col">Motion</th><th scope="col">GPS</th><th scope="col">IMU</th><th scope="col">V2V</th><th scope="col">Risk / TTC</th></tr></thead>
              <tbody>
                {vehicles.length ? vehicles.map((item) => <VehicleRow key={item.frame.vehicle_id} item={item} />) : (
                  <tr><td className="empty-state" colSpan={6}>{status === "connected" ? "No telemetry received. Start the local demo scenario to populate the fleet." : "Waiting for the telemetry service…"}</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </article>

        <aside className="panel system-panel" aria-label="System boundaries and risk evidence">
          <div className="panel-heading"><div><p className="eyebrow">SYSTEM STATUS</p><h2>Safety boundary</h2></div><span className="status-chip">MONITOR</span></div>
          <div className="system-row"><span>QNX execution</span><strong>{fleet?.qnx_execution ? "Verified target" : "Not active"}</strong></div>
          <div className="system-row"><span>Adapter</span><strong>{fleet?.adapter_mode ?? "mock"}</strong></div>
          <div className="system-row"><span>V2X reports</span><strong>{trustedLinks ? "Receiving" : "Waiting"}</strong></div>
          <p className="boundary-note">This workspace reports host/mock execution. Risk analysis is advisory and never commands braking or steering.</p>
          <div className="evidence-heading"><p className="eyebrow">ADVISORY EVIDENCE</p><span>{evidence.length} signals</span></div>
          <ul className="evidence-list">
            {evidence.slice(-8).reverse().map((item, index) => (
              <li key={`${item.vehicleId}-${item.source}-${index}`}>
                <span className="evidence-source">{item.vehicleId} · {item.source.replaceAll("_", " ")}</span>
                <span>{item.explanation}</span>
                {item.closest_approach_m != null && <small>Projected miss distance {item.closest_approach_m.toFixed(1)} m</small>}
              </li>
            ))}
            {!evidence.length && <li className="muted">Evidence appears when vehicle telemetry arrives.</li>}
          </ul>
        </aside>
      </section>
      <section className="panel event-panel" aria-label="Recent telemetry events">
        <div className="panel-heading"><div><p className="eyebrow">AUDIT WINDOW</p><h2>Recent telemetry events</h2></div><span className="runtime-tag">Newest first</span></div>
        <ol className="event-list">
          {[...(fleet?.recent_events ?? [])].reverse().map((event) => (
            <li key={`${event.vehicle_id}-${event.sequence}`}>
              <time dateTime={event.observed_at}>{new Date(event.observed_at).toLocaleTimeString()}</time>
              <strong>{event.vehicle_id}</strong>
              <span>Frame {event.sequence}</span>
              <span className={`risk-pill ${event.risk_level}`}>{riskLabel[event.risk_level]} · {(event.risk_score * 100).toFixed(0)}%</span>
              <span className="event-ttc">{event.time_to_collision_s == null ? "TTC —" : `TTC ${event.time_to_collision_s.toFixed(2)} s`}</span>
            </li>
          ))}
          {!fleet?.recent_events.length && <li className="empty-state">No telemetry events retained yet.</li>}
        </ol>
      </section>
      <footer><span>VIGILANT-X · Engineering build</span><span>GPS + IMU primary · Vision supplementary · AI advisory</span></footer>
    </main>
  );
}
