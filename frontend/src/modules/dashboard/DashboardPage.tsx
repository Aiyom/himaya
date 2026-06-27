import { Alert, Button, Loader, Text, Title, Tooltip } from '@mantine/core';
import { RefreshCw, ShieldCheck } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { useApiQuery } from '@/hooks/useApi';
import { SecurityCommandCenter } from '@/modules/security/SecurityCommandCenter';
import type { SecuritySnapshot } from '@/modules/security/types';

export function DashboardPage() {
  const { t } = useTranslation();
  const query = useApiQuery<SecuritySnapshot>(['dashboard-security'], '/api/v1/dashboard/security');

  if (query.isLoading) return <div className="page-loading"><Loader /></div>;
  if (query.isError || !query.data) return <Alert color="red">{t('common.error')}</Alert>;

  return (
    <div className="client-command-page">
      <header className="console-header animate-in">
        <div>
          <div className="console-eyebrow"><ShieldCheck size={15} /> {t('security.clientWorkspace')}</div>
          <Title order={1}>{t('dashboard.title')}</Title>
          <Text c="dimmed">{t('security.clientSubtitle')}</Text>
        </div>
        <Tooltip label={t('common.refresh')}>
          <Button className="icon-action" variant="default" loading={query.isFetching} aria-label={t('common.refresh')} onClick={() => void query.refetch()}>
            <RefreshCw size={18} />
          </Button>
        </Tooltip>
      </header>
      <SecurityCommandCenter snapshot={query.data} />
    </div>
  );
}
