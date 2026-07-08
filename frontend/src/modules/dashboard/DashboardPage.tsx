import { Alert, Badge, Button, Loader, Text, Title, Tooltip } from '@mantine/core';
import {
  BellRing,
  Database,
  FileCheck2,
  Globe2,
  RefreshCw,
  ShieldCheck,
  TimerReset,
} from 'lucide-react';
import { useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import type {
  DiscoveryLatest,
  DSRRecord,
  IncidentRecord,
  RetentionRecord,
  VendorRecord,
} from '@/api/types';
import { useApiQuery } from '@/hooks/useApi';
import { SecurityCommandCenter } from '@/modules/security/SecurityCommandCenter';
import type { SecuritySnapshot } from '@/modules/security/types';

export function DashboardPage() {
  const { t } = useTranslation();
  const query = useApiQuery<SecuritySnapshot>(['dashboard-security'], '/api/v1/dashboard/security');
  const discoveryQuery = useApiQuery<DiscoveryLatest>(['discovery'], '/api/v1/discovery/latest');
  const dsrQuery = useApiQuery<DSRRecord[]>(['privacy-ops', 'dsr'], '/api/v1/privacy-ops/dsr');
  const incidentQuery = useApiQuery<IncidentRecord[]>(['privacy-ops', 'incidents'], '/api/v1/privacy-ops/incidents');
  const retentionQuery = useApiQuery<RetentionRecord[]>(['privacy-ops', 'retention'], '/api/v1/privacy-ops/retention');
  const vendorQuery = useApiQuery<VendorRecord[]>(['privacy-ops', 'vendors'], '/api/v1/privacy-ops/vendors');

  const ops = useMemo(() => {
    const now = Date.now();
    const discovery = discoveryQuery.data && Array.isArray(discoveryQuery.data.tables) ? discoveryQuery.data : null;
    const dsr = Array.isArray(dsrQuery.data) ? dsrQuery.data : [];
    const incidents = Array.isArray(incidentQuery.data) ? incidentQuery.data : [];
    const retention = Array.isArray(retentionQuery.data) ? retentionQuery.data : [];
    const vendors = Array.isArray(vendorQuery.data) ? vendorQuery.data : [];
    const discoveryFindings = discovery?.tables.flatMap((table) => table.findings) ?? [];

    return {
      discovery,
      piiColumns: discoveryFindings.length,
      piiRecords: discoveryFindings.reduce((sum, finding) => sum + finding.count, 0),
      openDsr: dsr.filter((item) => !['closed', 'completed', 'rejected'].includes(item.status)).length,
      overdueDsr: dsr.filter((item) => !['closed', 'completed', 'rejected'].includes(item.status) && Date.parse(item.due_at) < now).length,
      openIncidents: incidents.filter((item) => !['closed', 'resolved'].includes(item.status)).length,
      highIncidents: incidents.filter((item) => ['high', 'critical'].includes(item.severity) && !['closed', 'resolved'].includes(item.status)).length,
      retentionDue: retention.filter((item) => item.status === 'scheduled' && !item.legal_hold && Date.parse(item.scheduled_at) < now).length,
      crossBorderVendors: vendors.filter((item) => item.cross_border).length,
      highRiskVendors: vendors.filter((item) => item.risk_score >= 70).length,
      topFindings: discoveryFindings.slice(0, 6),
    };
  }, [discoveryQuery.data, dsrQuery.data, incidentQuery.data, retentionQuery.data, vendorQuery.data]);

  if (query.isLoading) return <div className="page-loading"><Loader /></div>;
  if (query.isError || !query.data) return <Alert color="red">{t('common.error')}</Alert>;

  const refreshAll = () => {
    void query.refetch();
    void discoveryQuery.refetch();
    void dsrQuery.refetch();
    void incidentQuery.refetch();
    void retentionQuery.refetch();
    void vendorQuery.refetch();
  };

  return (
    <div className="client-command-page">
      <header className="console-header animate-in">
        <div>
          <div className="console-eyebrow"><ShieldCheck size={15} /> {t('security.clientWorkspace')}</div>
          <Title order={1}>{t('dashboard.title')}</Title>
          <Text c="dimmed">{t('security.clientSubtitle')}</Text>
        </div>
        <Tooltip label={t('common.refresh')}>
          <Button className="icon-action" variant="default" loading={query.isFetching} aria-label={t('common.refresh')} onClick={refreshAll}>
            <RefreshCw size={18} />
          </Button>
        </Tooltip>
      </header>
      <section className="client-ops-panel animate-in delay-1">
        <div className="client-ops-hero">
          <span className="live-label"><span className="live-dot" /> {t('dashboard.ops.live')}</span>
          <Title order={2}>{t('dashboard.ops.title')}</Title>
          <Text>{t('dashboard.ops.subtitle')}</Text>
          <div className="client-ops-chips">
            {ops.topFindings.map((finding) => (
              <Badge key={`${finding.table_name}-${finding.column_name}-${finding.pii_type}`} variant="light" color={finding.nca_level >= 3 ? 'red' : 'cyan'}>
                {finding.pii_type} · {finding.count}
              </Badge>
            ))}
            {ops.topFindings.length === 0 && <Badge color="green" variant="light">{t('admin.noFindings')}</Badge>}
          </div>
        </div>
        <div className="client-ops-grid">
          <OpsMetric icon={Database} label={t('dashboard.ops.piiColumns')} value={ops.piiColumns} meta={`${ops.piiRecords} ${t('admin.detail.records')}`} tone={ops.piiColumns ? 'danger' : 'good'} />
          <OpsMetric icon={TimerReset} label={t('privacyOps.metrics.openDsr')} value={ops.openDsr} meta={t('admin.privacyCockpit.overdue', { count: ops.overdueDsr })} tone={ops.overdueDsr ? 'danger' : 'good'} />
          <OpsMetric icon={BellRing} label={t('privacyOps.metrics.openIncidents')} value={ops.openIncidents} meta={t('admin.privacyCockpit.highRisk', { count: ops.highIncidents })} tone={ops.highIncidents ? 'danger' : 'warn'} />
          <OpsMetric icon={FileCheck2} label={t('privacyOps.metrics.retentionDue')} value={ops.retentionDue} meta={t('dashboard.ops.readyTasks')} tone={ops.retentionDue ? 'warn' : 'good'} />
          <OpsMetric icon={Globe2} label={t('privacyOps.metrics.crossBorder')} value={ops.crossBorderVendors} meta={t('admin.privacyCockpit.vendorRisk', { count: ops.highRiskVendors })} tone={ops.highRiskVendors ? 'danger' : 'good'} />
        </div>
        <div className="client-ops-source">
          <Database size={18} />
          <div>
            <span>{t('admin.detail.latestDiscovery')}</span>
            <strong>{ops.discovery?.source_name ?? ops.discovery?.source_type ?? t('common.noData')}</strong>
          </div>
        </div>
      </section>
      <SecurityCommandCenter snapshot={query.data} />
    </div>
  );
}

type OpsMetricProps = {
  icon: typeof Database;
  label: string;
  value: number;
  meta: string;
  tone: 'good' | 'warn' | 'danger';
};

function OpsMetric({ icon: Icon, label, value, meta, tone }: OpsMetricProps) {
  return (
    <article className={`client-ops-metric client-ops-${tone}`}>
      <span className="command-card-icon"><Icon size={21} /></span>
      <div>
        <span>{label}</span>
        <strong>{value}</strong>
        <small>{meta}</small>
      </div>
    </article>
  );
}
