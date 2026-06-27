import { Button, RingProgress, Title } from '@mantine/core';
import { RefreshCcw } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import type { DashboardStats } from '@/api/types';
import { useApiQuery } from '@/hooks/useApi';

const fallback: DashboardStats = { total_scans: 0, pii_found: 0, compliance_score: 0, agents_connected: 0, high_risk_findings: 0 };

export function DashboardPage() {
  const { t } = useTranslation();
  const query = useApiQuery<DashboardStats>(['dashboard'], '/api/v1/dashboard/stats');
  const stats = query.data ?? fallback;
  return (
    <>
      <div className="toolbar">
        <Title order={2}>{t('dashboard.title')}</Title>
        <Button leftSection={<RefreshCcw size={16} />} variant="light" onClick={() => void query.refetch()}>{t('common.refresh')}</Button>
      </div>
      <section className="grid stats">
        <Stat label={t('dashboard.totalScans')} value={stats.total_scans} />
        <Stat label={t('dashboard.piiFound')} value={stats.pii_found} />
        <Stat label={t('dashboard.agents')} value={stats.agents_connected} />
        <Stat label={t('dashboard.highRisk')} value={stats.high_risk_findings} />
      </section>
      <section className="card" style={{ marginTop: 16 }}>
        <Title order={3}>{t('dashboard.complianceScore')}</Title>
        <RingProgress size={160} thickness={16} sections={[{ value: stats.compliance_score, color: 'teal' }]} label={<div className="stat-value">{stats.compliance_score}%</div>} />
      </section>
    </>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return <div className="card"><div className="muted">{label}</div><div className="stat-value">{value}</div></div>;
}
