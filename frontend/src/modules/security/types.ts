export type FrameworkScore = {
  framework: string;
  total_controls: number;
  automatable: number;
  manual: number;
  passed: number;
  failed: number;
  score_percent: number;
};

export type SecurityFinding = {
  id: string;
  auditor: string;
  check_name: string;
  status: 'pass' | 'fail' | 'info' | 'error' | 'manual';
  severity: 'critical' | 'high' | 'warning' | 'info';
  detail: string;
  evidence: Record<string, unknown>;
  controls: string[];
};

export type Remediation = {
  id: string;
  finding: SecurityFinding;
  remediation_type: string;
  risk_level: number;
  steps: Array<{ description: string; sql: string }>;
  dry_run_result: string | null;
  impact: string;
  downtime_estimate: string;
  expected_after: string;
  status: 'pending_approval' | 'approved' | 'rejected' | 'success' | 'rolled_back' | 'expired';
  approved_at: string | null;
  expires_at: string;
  created_at: string;
};

export type SecuritySnapshot = {
  company: { name: string; schema_name: string };
  summary: {
    score: number;
    total_findings: number;
    failed_findings: number;
    critical_findings: number;
    manual_findings: number;
    pending_remediations: number;
    online_agents: number;
  };
  latest_report: null | {
    id: string;
    score_percent: number;
    passed_controls: number;
    failed_controls: number;
    manual_controls: number;
    framework_scores: FrameworkScore[];
    created_at: string;
  };
  history: Array<{
    id: string;
    score_percent: number;
    framework_scores: FrameworkScore[];
    created_at: string;
  }>;
  findings: SecurityFinding[];
  events: Array<{
    id: string;
    event_type: string;
    severity: string;
    risk_score: number;
    details: Record<string, unknown>;
    related_controls: string[];
    recommended_action: string;
    created_at: string;
  }>;
  heartbeats: Array<{
    id: string;
    metrics: {
      database_reachable?: boolean;
      active_connections?: number;
      tracked_queries?: number;
      anomalies_detected?: number;
      rules_enabled?: number;
      query_monitor_available?: boolean;
    };
    created_at: string;
  }>;
  agents: Array<{
    id: string;
    name: string;
    is_active: boolean;
    is_online: boolean;
    last_heartbeat_at: string | null;
    last_scan_at: string | null;
  }>;
  remediations: Remediation[];
};
