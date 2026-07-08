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

export type PrivacyStats = {
  dsr_total: number;
  dsr_open: number;
  dsr_overdue: number;
  consents_total: number;
  consents_active: number;
  consents_withdrawn: number;
  incidents_total: number;
  incidents_open: number;
  incidents_high_risk: number;
  incidents_overdue_notice: number;
  retention_total: number;
  retention_scheduled: number;
  retention_due: number;
  retention_legal_hold: number;
  vendors_total: number;
  vendors_high_risk: number;
  vendors_cross_border: number;
};

export type PrivacyBaseRecord = {
  id: string;
  tenant_schema: string;
  status: string;
  created_at: string;
  updated_at: string;
};

export type DSRRecord = PrivacyBaseRecord & {
  request_type: 'access' | 'correction' | 'deletion' | 'portability' | 'withdrawal';
  subject_name: string;
  subject_email: string;
  identity_verified: boolean;
  due_at: string;
  details: Record<string, unknown>;
};

export type ConsentRecord = PrivacyBaseRecord & {
  subject_ref: string;
  purpose: string;
  policy_version: string;
  evidence: Record<string, unknown>;
  granted_at: string | null;
  withdrawn_at: string | null;
};

export type IncidentRecord = PrivacyBaseRecord & {
  title: string;
  severity: 'low' | 'medium' | 'high' | 'critical';
  discovered_at: string;
  notification_due_at: string;
  authority_notified_at: string | null;
  subjects_notified_at: string | null;
  details: Record<string, unknown>;
};

export type RetentionRecord = PrivacyBaseRecord & {
  data_category: string;
  target_system: string;
  action: 'delete' | 'anonymize' | 'archive';
  scheduled_at: string;
  legal_hold: boolean;
  evidence: Record<string, unknown>;
};

export type VendorRecord = PrivacyBaseRecord & {
  vendor_name: string;
  risk_score: number;
  cross_border: boolean;
  transfer_country: string | null;
  safeguards: string | null;
  answers: Record<string, unknown>;
};
