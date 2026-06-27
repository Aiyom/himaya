import { Card, Tabs, Text, Title } from '@mantine/core';
import { useTranslation } from 'react-i18next';
import type { DiscoveryLatest } from '@/api/types';
import { useApiQuery } from '@/hooks/useApi';
import { PIIHeatmap } from './components/PIIHeatmap';
import { ScanResultsTable } from './components/ScanResultsTable';

export function DiscoveryPage() {
  const { t } = useTranslation();
  const { data, isLoading } = useApiQuery<DiscoveryLatest>(
    ['discovery'],
    '/api/v1/discovery/latest',
  );
  const findings = data?.tables.flatMap((table) => table.findings) ?? [];
  return (
    <>
      <div className="toolbar"><Title order={2}>{t('discovery.title')}</Title></div>
      <Card withBorder>
        {isLoading ? <Text>{t('common.loading')}</Text> : findings.length === 0 ? (
          <Text c="dimmed">{t('discovery.noScans')}</Text>
        ) : (
          <Tabs defaultValue="table">
            <Tabs.List>
              <Tabs.Tab value="table">{t('discovery.scanResults')}</Tabs.Tab>
              <Tabs.Tab value="heatmap">{t('discovery.heatmap')}</Tabs.Tab>
            </Tabs.List>
            <Tabs.Panel value="table" pt="md">
              <ScanResultsTable tables={data?.tables ?? []} />
            </Tabs.Panel>
            <Tabs.Panel value="heatmap" pt="md">
              <PIIHeatmap data={findings} />
            </Tabs.Panel>
          </Tabs>
        )}
      </Card>
    </>
  );
}
