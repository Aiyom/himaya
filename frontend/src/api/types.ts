export type ApiError = {
  code: string;
  message: string;
  details?: Record<string, unknown>;
};

export type ApiMeta = {
  page?: number;
  per_page?: number;
  total?: number;
  total_pages?: number;
};

export type ApiResponse<T> = {
  data: T | null;
  error: ApiError | null;
  meta: ApiMeta | null;
};

export function isApiError(response: ApiResponse<unknown>) {
  return response.error !== null;
}

export type DashboardStats = {
  total_scans: number;
  pii_found: number;
  compliance_score: number;
  agents_connected: number;
  high_risk_findings: number;
};

export type DiscoveryFinding = {
  table_name: string;
  column_name: string;
  pii_type: string;
  count: number;
  nca_level: number;
  confidence: number;
  sample_detected: boolean;
};

export type DiscoveryTable = {
  table_name: string;
  row_count: number;
  findings: DiscoveryFinding[];
};

export type DiscoveryLatest = {
  scan_id: string | null;
  source_type: string | null;
  source_name: string | null;
  findings_count: number;
  tables: DiscoveryTable[];
};

export type PolicyResponse = {
  id: string;
  title: string;
  language: string;
  content: string;
  source: 'jais' | 'template';
  policy_type: string;
  company_name: string;
  sector: string;
  created_at: string;
};

export type PolicyHistoryItem = {
  id: string;
  title: string;
  policy_type: string;
  source: 'jais' | 'template';
  company_name: string;
  created_at: string;
};

export type RopaActivity = {
  id: string;
  name: string;
  purpose: string;
  legal_basis: string;
  data_categories: string[];
  recipients: string[];
  retention_period: string;
};
