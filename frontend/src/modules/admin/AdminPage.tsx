import { Alert, Badge, Button, Loader, Text, Title, Tooltip } from '@mantine/core';
import { Activity, Building2, Database, RefreshCw, ShieldCheck, TriangleAlert } from 'lucide-react';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Navigate } from 'react-router-dom';
import { api } from '@/api/client';
import { useAuth } from '@/auth/AuthProvider';
import { useApiQuery } from '@/hooks/useApi';
import { SecurityCommandCenter } from '@/modules/security/SecurityCommandCenter';
import type { Remediation, SecuritySnapshot } from '@/modules/security/types';

type CompanyStatus = 'critical' | 'attention' | 'clear' | 'not_scanned';

type CompanySummary = {
  id: string;
  name: string;
  schema_name: string;
  is_active: boolean;
  users_count: number;
  agents_count: number;
  active_agents: number;
  scans_count: number;
  last_scan_at: string | null;
  findings_count: number;
  high_risk_findings: number;
  pii_findings_count: number;
  pending_remediations: number;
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

type CompanyDetail = {
  company: CompanySummary;
  security: SecuritySnapshot;
};

const statusColor: Record<CompanyStatus, string> = {
  critical: 'red',
  attention: 'yellow',
  clear: 'green',
  not_scanned: 'gray',
};

export function AdminPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const [selectedCompanyId, setSelectedCompanyId] = useState<string | null>(null);
  const [actionId, setActionId] = useState<string | null>(null);
  const overview = useApiQuery<AdminOverview>(['admin-overview'], '/api/v1/admin/overview');
  const activeCompanyId = selectedCompanyId ?? overview.data?.companies[0]?.id ?? null;
  const detail = useApiQuery<CompanyDetail>(
    ['admin-company', activeCompanyId ?? 'none'],
    `/api/v1/admin/companies/${activeCompanyId ?? 'none'}`,
    { enabled: activeCompanyId !== null },
  );

  if (user?.role !== 'platform_admin') return <Navigate to="/" replace />;
  if (overview.isLoading) return <div className="page-loading"><Loader /></div>;
  if (overview.isError || !overview.data) return <Alert color="red">{t('common.error')}</Alert>;

  const { totals, companies } = overview.data;

  async function handleDecision(item: Remediation, decision: 'approve' | 'reject') {
    setActionId(item.id);
    try {
      await api.post(`/api/v1/admin/remediations/${item.id}/${decision}`);
      await Promise.all([detail.refetch(), overview.refetch()]);
    } finally {
      setActionId(null);
    }
  }

  return (
    <div className="admin-console">
      <header className="console-header animate-in">
        <div>
          <div className="console-eyebrow"><Building2 size={15} /> {t('admin.platformConsole')}</div>
          <Title order={1}>{t('admin.title')}</Title>
          <Text c="dimmed">{t('admin.subtitle')}</Text>
        </div>
        <Tooltip label={t('common.refresh')}>
          <Button className="icon-action" variant="default" loading={overview.isFetching} aria-label={t('common.refresh')} onClick={() => void overview.refetch()}>
            <RefreshCw size={18} />
          </Button>
        </Tooltip>
      </header>

      <section className="platform-metrics animate-in delay-1" aria-label={t('admin.summary')}>
        <PlatformMetric icon={Building2} label={t('admin.companies')} value={totals.companies} tone="ink" />
        <PlatformMetric icon={Activity} label={t('admin.activeAgents')} value={totals.active_agents} tone="good" />
        <PlatformMetric icon={Database} label={t('admin.scanned')} value={totals.scanned_companies} tone="cyan" />
        <PlatformMetric icon={TriangleAlert} label={t('admin.highRisk')} value={totals.high_risk_findings} tone="danger" />
      </section>

      <section className="portfolio-section animate-in delay-2">
        <div className="section-heading">
          <div><Text className="section-kicker">{t('admin.portfolio')}</Text><Title order={2}>{t('admin.companyList')}</Title></div>
          <Text size="sm" c="dimmed">{totals.findings} {t('admin.findings').toLowerCase()}</Text>
        </div>
        <div className="company-portfolio">
          {companies.map((company) => {
            const score = company.compliance_score ?? 0;
            const selected = activeCompanyId === company.id;
            return (
              <button type="button" className={`company-tile ${selected ? 'selected' : ''}`} key={company.id} onClick={() => setSelectedCompanyId(company.id)}>
                <div className="company-tile-head">
                  <div><strong>{company.name}</strong><span>{company.active_agents}/{company.agents_count} {t('admin.agents').toLowerCase()}</span></div>
                  <Badge color={statusColor[company.status]} variant="light">{t(`admin.statuses.${company.status}`)}</Badge>
                </div>
                <div className="company-score-row">
                  <div className={`mini-score ${score < 50 ? 'danger' : score < 75 ? 'watch' : 'good'}`} style={{ '--score': `${score * 3.6}deg` } as React.CSSProperties}><span>{score}%</span></div>
                  <div className="company-signals">
                    <span><b>{company.high_risk_findings}</b>{t('admin.highRisk')}</span>
                    <span><b>{company.pending_remediations ?? 0}</b>{t('security.pending')}</span>
                  </div>
                  <ShieldCheck size={20} className="tile-arrow" />
                </div>
              </button>
            );
          })}
        </div>
      </section>

      <section className="company-detail-shell" aria-live="polite">
        {detail.isLoading && <div className="page-loading"><Loader /></div>}
        {detail.isError && <Alert color="red">{t('common.error')}</Alert>}
        {detail.data && (
          <SecurityCommandCenter
            snapshot={detail.data.security}
            canManageRemediation
            actionId={actionId}
            onDecision={handleDecision}
          />
        )}
      </section>
    </div>
  );
}

function PlatformMetric({ icon: Icon, label, value, tone }: { icon: typeof Building2; label: string; value: number; tone: string }) {
  return <div className={`platform-metric metric-${tone}`}><Icon size={19} /><div><span>{label}</span><strong>{value}</strong></div></div>;
}
