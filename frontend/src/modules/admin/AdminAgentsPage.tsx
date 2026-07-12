import { Alert, Badge, Loader, Table, Text, Title } from '@mantine/core';
import { Activity, Bot, Database, Radar } from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Navigate, useNavigate } from 'react-router-dom';
import { useAuth } from '@/auth/AuthProvider';
import { useApiQuery } from '@/hooks/useApi';

type AgentHealth = {
  id: string;
  name: string;
  company_id: string;
  company_name: string;
  tenant_schema: string;
  is_active: boolean;
  is_online: boolean;
  last_used_at: string | null;
  last_heartbeat_at: string | null;
  last_scan_at: string | null;
  metrics: Record<string, number | boolean | string | null>;
  capabilities: {
    database_reachable: boolean;
    query_monitor: boolean;
    export_file_monitor: boolean;
    baseline_ready: boolean;
  };
};

type AgentsHealthResponse = {
  agents: AgentHealth[];
  summary: {
    total: number;
    online: number;
    offline: number;
    query_monitor: number;
    export_file_monitor: number;
  };
};

export function AdminAgentsPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const navigate = useNavigate();
  const health = useApiQuery<AgentsHealthResponse>(['admin-agents-health'], '/api/v1/admin/agents-health');

  if (user?.role !== 'platform_admin') return <Navigate to="/" replace />;
  if (health.isLoading) return <div className="page-loading"><Loader /></div>;
  if (health.isError || !health.data) return <Alert color="red">{t('common.error')}</Alert>;

  return (
    <div className="admin-console">
      <header className="console-header animate-in">
        <div>
          <div className="console-eyebrow"><Bot size={15} /> {t('admin.agentsPage.title')}</div>
          <Title order={1}>{t('admin.agentsPage.title')}</Title>
          <Text c="dimmed">{t('admin.agentsPage.subtitle')}</Text>
        </div>
      </header>

      <section className="platform-metrics animate-in delay-1">
        <AgentMetric icon={Bot} label={t('admin.agentsPage.title')} value={health.data.summary.total} tone="ink" />
        <AgentMetric icon={Activity} label={t('admin.agentsPage.online')} value={health.data.summary.online} tone="good" />
        <AgentMetric icon={Radar} label={t('security.queryActive')} value={health.data.summary.query_monitor} tone="cyan" />
        <AgentMetric icon={Database} label={t('admin.agentsPage.exportWatcher')} value={health.data.summary.export_file_monitor} tone="good" />
      </section>

      <section className="portfolio-section animate-in delay-2">
        <div className="section-heading">
          <div><Text className="section-kicker">{t('admin.agentsPage.capabilities')}</Text><Title order={2}>{t('admin.agentsPage.title')}</Title></div>
          <Text size="sm" c="dimmed">{health.data.summary.online}/{health.data.summary.total} {t('admin.agentsPage.online')}</Text>
        </div>
        <div className="table-scroll">
        <Table className="admin-table" highlightOnHover>
          <Table.Thead>
            <Table.Tr>
              <Table.Th>{t('admin.agentsPage.company')}</Table.Th>
              <Table.Th>{t('admin.agentsPage.agent')}</Table.Th>
              <Table.Th>{t('admin.agentsPage.status')}</Table.Th>
              <Table.Th>{t('admin.agentsPage.lastHeartbeat')}</Table.Th>
              <Table.Th>{t('admin.agentsPage.capabilities')}</Table.Th>
              <Table.Th>{t('admin.agentsPage.metrics')}</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {health.data.agents.length === 0 && (
              <Table.Tr><Table.Td colSpan={6}><Text ta="center" c="dimmed" py="xl">{t('common.noData')}</Text></Table.Td></Table.Tr>
            )}
            {health.data.agents.map((a) => (
              <Table.Tr key={a.id} style={{ cursor: 'pointer' }} onClick={() => navigate(`/admin/companies/${a.company_id}`)}>
                <Table.Td><strong>{a.company_name}</strong></Table.Td>
                <Table.Td>{a.name}</Table.Td>
                <Table.Td><Badge color={a.is_online ? 'green' : a.is_active ? 'yellow' : 'gray'} variant="light">{a.is_online ? t('admin.agentsPage.online') : t('admin.agentsPage.offline')}</Badge></Table.Td>
                <Table.Td><span className="text-muted">{a.last_heartbeat_at ? new Date(a.last_heartbeat_at).toLocaleString() : '—'}</span></Table.Td>
                <Table.Td>
                  <div className="event-detail-tags">
                    <span>{t('admin.agentsPage.db')}: {a.capabilities.database_reachable ? t('admin.agentsPage.on') : t('admin.agentsPage.off')}</span>
                    <span>{t('admin.agentsPage.query')}: {a.capabilities.query_monitor ? t('admin.agentsPage.on') : t('admin.agentsPage.off')}</span>
                    <span>{t('admin.agentsPage.export')}: {a.capabilities.export_file_monitor ? t('admin.agentsPage.on') : t('admin.agentsPage.off')}</span>
                    <span>{t('admin.agentsPage.baseline')}: {a.capabilities.baseline_ready ? t('admin.agentsPage.ready') : t('admin.agentsPage.learning')}</span>
                  </div>
                </Table.Td>
                <Table.Td>
                  <span className="text-muted">
                    {(a.metrics.tracked_queries ?? 0).toString()} {t('admin.agentsPage.queries')} · {(a.metrics.anomalies_detected ?? 0).toString()} {t('admin.agentsPage.anomalies')}
                  </span>
                </Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
        </div>
      </section>
    </div>
  );
}

function AgentMetric({ icon: Icon, label, value, tone }: { icon: LucideIcon; label: string; value: number; tone: string }) {
  return (
    <div className={`platform-metric metric-${tone}`}><Icon size={19} /><div><span>{label}</span><strong>{value}</strong></div></div>
  );
}
