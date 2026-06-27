import { Alert, Badge, Button, Group, Loader, Progress, Text, Title, Tooltip } from '@mantine/core';
import { Eye, RefreshCw } from 'lucide-react';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Navigate } from 'react-router-dom';
import { useAuth } from '@/auth/AuthProvider';
import { useApiQuery } from '@/hooks/useApi';

type CompanyStatus = 'critical' | 'attention' | 'clear' | 'not_scanned';

type CompanySummary = {
  id: string;
  name: string;
  is_active: boolean;
  users_count: number;
  agents_count: number;
  active_agents: number;
  scans_count: number;
  last_scan_at: string | null;
  findings_count: number;
  high_risk_findings: number;
  affected_tables: number;
  matched_values: number;
  compliance_score: number | null;
  status: CompanyStatus;
};

type AdminOverview = {
  totals: {
    companies: number;
    scanned_companies: number;
    active_agents: number;
    findings: number;
    high_risk_findings: number;
  };
  companies: CompanySummary[];
};

type Finding = {
  table_name: string;
  column_name: string;
  pii_type: string;
  count: number;
  nca_level: number;
  confidence: number;
};

type CompanyDetail = {
  company: CompanySummary;
  discovery: {
    scan_id: string | null;
    findings_count: number;
    tables: Array<{ table_name: string; findings: Finding[] }>;
  };
};

const statusColors: Record<CompanyStatus, string> = {
  critical: 'red',
  attention: 'yellow',
  clear: 'green',
  not_scanned: 'gray',
};

export function AdminPage() {
  const { t, i18n } = useTranslation();
  const { user } = useAuth();
  const [selectedCompanyId, setSelectedCompanyId] = useState<string | null>(null);
  const overview = useApiQuery<AdminOverview>(['admin-overview'], '/api/v1/admin/overview');
  const detail = useApiQuery<CompanyDetail>(
    ['admin-company', selectedCompanyId ?? 'none'],
    `/api/v1/admin/companies/${selectedCompanyId ?? 'none'}`,
    { enabled: selectedCompanyId !== null },
  );

  if (user?.role !== 'platform_admin') return <Navigate to="/" replace />;
  if (overview.isLoading) return <div className="page-loading"><Loader /></div>;
  if (overview.isError || !overview.data) return <Alert color="red">{t('common.error')}</Alert>;

  const { totals, companies } = overview.data;
  const locale = i18n.resolvedLanguage === 'ar' ? 'ar-SA' : i18n.resolvedLanguage === 'ru' ? 'ru-RU' : 'en-US';

  return (
    <div>
      <div className="toolbar">
        <div>
          <Title order={1}>{t('admin.title')}</Title>
          <Text c="dimmed">{t('admin.subtitle')}</Text>
        </div>
        <Button
          variant="default"
          leftSection={<RefreshCw size={16} />}
          loading={overview.isFetching}
          onClick={() => void overview.refetch()}
        >
          {t('common.refresh')}
        </Button>
      </div>

      <section className="grid stats" aria-label={t('admin.summary')}>
        <div className="card"><Text c="dimmed">{t('admin.companies')}</Text><div className="stat-value">{totals.companies}</div></div>
        <div className="card"><Text c="dimmed">{t('admin.scanned')}</Text><div className="stat-value">{totals.scanned_companies}</div></div>
        <div className="card"><Text c="dimmed">{t('admin.activeAgents')}</Text><div className="stat-value">{totals.active_agents}</div></div>
        <div className="card"><Text c="dimmed">{t('admin.highRisk')}</Text><div className="stat-value danger-value">{totals.high_risk_findings}</div></div>
      </section>

      <section className="admin-section">
        <Title order={2}>{t('admin.companyList')}</Title>
        <div className="table-scroll">
          <table className="table admin-table">
            <thead>
              <tr>
                <th>{t('admin.company')}</th>
                <th>{t('admin.status')}</th>
                <th>{t('admin.lastScan')}</th>
                <th>{t('admin.agents')}</th>
                <th>{t('admin.findings')}</th>
                <th>{t('admin.highRisk')}</th>
                <th>{t('admin.score')}</th>
                <th aria-label={t('admin.openCompany')} />
              </tr>
            </thead>
            <tbody>
              {companies.map((company) => (
                <tr key={company.id} className={selectedCompanyId === company.id ? 'selected-row' : undefined}>
                  <td><strong>{company.name}</strong><Text size="xs" c="dimmed">{t('admin.users')}: {company.users_count}</Text></td>
                  <td><Badge color={statusColors[company.status]} variant="light">{t(`admin.statuses.${company.status}`)}</Badge></td>
                  <td>{company.last_scan_at ? new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeStyle: 'short' }).format(new Date(company.last_scan_at)) : '—'}</td>
                  <td>{company.active_agents}/{company.agents_count}</td>
                  <td>{company.findings_count}</td>
                  <td>{company.high_risk_findings}</td>
                  <td className="score-cell">
                    {company.compliance_score === null ? '—' : (
                      <><Progress value={company.compliance_score} color={company.high_risk_findings ? 'red' : 'green'} size="sm" /><Text size="xs">{company.compliance_score}%</Text></>
                    )}
                  </td>
                  <td>
                    <Tooltip label={t('admin.openCompany')}>
                      <Button
                        variant="subtle"
                        size="compact-sm"
                        aria-label={`${t('admin.openCompany')}: ${company.name}`}
                        onClick={() => setSelectedCompanyId(company.id)}
                      >
                        <Eye size={17} />
                      </Button>
                    </Tooltip>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {selectedCompanyId && (
        <section className="admin-section" aria-live="polite">
          {detail.isLoading && <div className="page-loading"><Loader /></div>}
          {detail.isError && <Alert color="red">{t('common.error')}</Alert>}
          {detail.data && (
            <>
              <Group justify="space-between" mb="md">
                <div>
                  <Title order={2}>{detail.data.company.name}</Title>
                  <Text c="dimmed">{t('admin.companyReport')}</Text>
                </div>
                <Badge color={statusColors[detail.data.company.status]} size="lg" variant="light">
                  {t(`admin.statuses.${detail.data.company.status}`)}
                </Badge>
              </Group>
              {detail.data.discovery.tables.length === 0 ? (
                <Alert color="green">{t('admin.noFindings')}</Alert>
              ) : (
                <div className="table-scroll">
                  <table className="table">
                    <thead><tr><th>{t('discovery.tables')}</th><th>{t('discovery.columns')}</th><th>{t('discovery.piiType')}</th><th>{t('discovery.rowCount')}</th><th>{t('discovery.ncaLevel')}</th><th>{t('discovery.confidence')}</th></tr></thead>
                    <tbody>
                      {detail.data.discovery.tables.flatMap((table) => table.findings.map((finding) => (
                        <tr key={`${table.table_name}-${finding.column_name}-${finding.pii_type}`}>
                          <td>{table.table_name}</td><td>{finding.column_name}</td><td>{finding.pii_type}</td><td>{finding.count}</td><td><Badge color={finding.nca_level >= 3 ? 'red' : 'blue'}>NCA {finding.nca_level}</Badge></td><td>{Math.round(finding.confidence * 100)}%</td>
                        </tr>
                      )))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}
        </section>
      )}
    </div>
  );
}
