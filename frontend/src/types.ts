export type RiskLevel = "low" | "guarded" | "elevated" | "high";
export type AdapterMode = "mock" | "qnx";

export interface RiskEvidence {
  source: string;
  score: number;
  explanation: string;
  time_to_collision_s?: number | null;
  distance_m?: number | null;
  closest_approach_m?: number | null;
}

export interface RiskAssessment {
  vehicle_id: string;
  sequence: number;
  level: RiskLevel;
  score: number;
  confidence: number;
  evidence: RiskEvidence[];
  advisory_only: true;
  direct_vehicle_control: false;
}

export interface TelemetryAccepted {
  status: "accepted";
  adapter_mode: AdapterMode;
  qnx_execution: boolean;
  frame: {
    schema_version: "1.0";
    vehicle_id: string;
    sequence: number;
    observed_at: string;
    gps: {
      latitude_deg: number;
      longitude_deg: number;
      speed_mps: number;
      course_deg: number;
      accuracy_m: number;
      observed_at: string;
      valid: boolean;
    };
    imu: {
      acceleration_x_mps2: number;
      acceleration_y_mps2: number;
      acceleration_z_mps2: number;
      angular_rate_x_rps: number;
      angular_rate_y_rps: number;
      angular_rate_z_rps: number;
      observed_at: string;
      valid: boolean;
    };
    vision: Array<{
      class_name: string;
      confidence: number;
      range_m?: number | null;
      bearing_deg?: number | null;
      observed_at: string;
    }>;
    v2v_peers: Array<{
      peer_id: string;
      latitude_deg: number;
      longitude_deg: number;
      speed_mps: number;
      course_deg: number;
      observed_at: string;
      authenticated: boolean;
    }>;
  };
  risk: RiskAssessment;
}

export interface FleetSnapshot {
  type: "fleet_snapshot";
  adapter_mode: AdapterMode;
  qnx_execution: boolean;
  vehicles: TelemetryAccepted[];
  recent_events: Array<{
    vehicle_id: string;
    sequence: number;
    observed_at: string;
    risk_level: RiskLevel;
    risk_score: number;
    time_to_collision_s: number | null;
  }>;
  event_count: number;
}
