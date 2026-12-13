import { useEffect, useState } from "react";
import { connectTelemetry } from "./telemetry";
import type { RiskLevel, TelemetryAccepted } from "./types";

const riskLabel: Record<RiskLevel, string> = {
  low: "Low",
  guarded: "Guarded",
  elevated: "Elevated",
  high: "High",
};

export function App() {
  const [status, setStatus] = useState("connecting");
  const [latest, setLatest] = useState<TelemetryAccepted | null>(null);

  useEffect(() => connectTelemetry(setLatest, setStatus), []);

  return (
    <main>
      <header className="topbar">
        <div>
          <p className="eyebrow">VIGILANT-X / ENGINEERING</p>
          <h1>Command center</h1>
        </div>
        <div className={`connection ${status}`} role="status">
          <span className="status-dot" /> Telemetry {status}
        </div>
      </header>

      <section className="grid" aria-label="Vehicle telemetry overview">
        <article className="panel">
          <p className="eyebrow">ACTIVE VEHICLE</p>
          <h2>{latest?.frame.vehicle_id ?? "Awaiting telemetry"}</h2>
          <p className="muted">Sequence {latest?.frame.sequence ?? "—"}</p>
          <div className="sensor-row">
            <span>GPS</span><strong>{latest ? `${latest.frame.gps.accuracy_m.toFixed(1)} m accuracy` : "No fix"}</strong>
          </div>
          <div className="sensor-row">
            <span>IMU</span><strong>{latest ? "Primary sensor" : "No sample"}</strong>
          </div>
          <div className="sensor-row">
            <span>Vision</span><strong>{latest ? `${latest.frame.vision.length} supplementary observations` : "Supplementary"}</strong>
          </div>
        </article>

        <article className="panel risk-panel">
          <p className="eyebrow">ADVISORY RISK</p>
          <h2 className={`risk-value ${latest?.risk.level ?? "unknown"}`}>
            {latest ? riskLabel[latest.risk.level] : "No assessment"}
          </h2>
          <p className="muted">Score {latest ? `${(latest.risk.score * 100).toFixed(0)}%` : "—"} · Confidence {latest ? `${(latest.risk.confidence * 100).toFixed(0)}%` : "—"}</p>
          <ul className="evidence-list">
            {latest?.risk.evidence.map((item) => (
              <li key={item.source}><span>{item.source.replaceAll("_", " ")}</span><span>{item.explanation}</span></li>
            )) ?? <li>Waiting for validated sensor frame</li>}
          </ul>
        </article>

        <article className="panel boundary-panel">
          <p className="eyebrow">SAFETY BOUNDARY</p>
          <h2>Mock adapter</h2>
          <p>Host simulation only. No QNX execution is active.</p>
          <p className="boundary-note">Advisory monitoring only. This system does not directly control vehicle brakes or steering.</p>
        </article>
      </section>
    </main>
  );
}
