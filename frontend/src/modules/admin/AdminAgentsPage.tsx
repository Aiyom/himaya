import { Alert, Badge, Loader, Table, Text, Title } from '@mantine/core';
import { Bot } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Navigate, useNavigate } from 'react-router-dom';
import { useAuth } from '@/auth/AuthProvider';
import { useApiQuery } from '@/hooks/useApi';
import type { AdminOverview } from './AdminPage';

export function AdminAgentsPage() {
  const { t } = useTranslation();
  const { user } = useAuth();
  const navigate = useNavigate();
  const overview = useApiQuery<AdminOverview>(['admin-overview'], '/api/v1/admin/overview');

  if (user?.role !== 'platform_admin') return <Navigate to="/" replace />;
  if (overview.isLoading) return <div className="page-loading"><Loader /></div>;
  if (overview.isError || !overview.data) return <Alert color="red">{t('common.error')}</Alert>;

  const agents = overview.data.companies.flatMap((c) =>
    Array.from({ length: c.agents_count }, (_, i) => ({
      companyId: c.id,
      companyName: c.name,
      index: i,
      isActive: i < c.active_agents,
      lastSeen: c.last_scan_at,
    })),
  );

  return (
    <div className="admin-console">
      <header className="console-header animate-in">
        <div>
          <div className="console-eyebrow"><Bot size={15} /> {t('admin.agentsPage.title')}</div>
          <Title order={1}>{t('admin.agentsPage.title')}</Title>
          <Text c="dimmed">{t('admin.agentsPage.subtitle')}</Text>
        </div>
      </header>

      <div className="table-scroll animate-in delay-1">
        <Table className="admin-table" highlightOnHover>
          <Table.Thead>
            <Table.Tr>
              <Table.Th>{t('admin.agentsPage.company')}</Table.Th>
              <Table.Th>{t('admin.agentsPage.agent')}</Table.Th>
              <Table.Th>{t('admin.agentsPage.status')}</Table.Th>
              <Table.Th>{t('admin.agentsPage.lastHeartbeat')}</Table.Th>
            </Table.Tr>
          </Table.Thead>
          <Table.Tbody>
            {agents.length === 0 && (
              <Table.Tr><Table.Td colSpan={4}><Text ta="center" c="dimmed" py="xl">{t('common.noData')}</Text></Table.Td></Table.Tr>
            )}
            {agents.map((a) => (
              <Table.Tr key={`${a.companyId}-${a.index}`} style={{ cursor: 'pointer' }} onClick={() => navigate(`/admin/companies/${a.companyId}`)}>
                <Table.Td><strong>{a.companyName}</strong></Table.Td>
                <Table.Td>Agent #{a.index + 1}</Table.Td>
                <Table.Td><Badge color={a.isActive ? 'green' : 'gray'} variant="light">{a.isActive ? t('admin.agentsPage.online') : t('admin.agentsPage.offline')}</Badge></Table.Td>
                <Table.Td><span className="text-muted">{a.lastSeen ? new Date(a.lastSeen).toLocaleString() : '—'}</span></Table.Td>
              </Table.Tr>
            ))}
          </Table.Tbody>
        </Table>
      </div>
    </div>
  );
}
