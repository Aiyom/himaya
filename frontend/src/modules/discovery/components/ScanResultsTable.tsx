import { Badge, Group, Progress, Table, Text } from '@mantine/core';
import { useTranslation } from 'react-i18next';
import type { DiscoveryTable } from '@/api/types';

const NCA_COLORS: Record<number, string> = {
  4: 'red',
  3: 'orange',
  2: 'yellow',
  1: 'gray',
};

export function ScanResultsTable({ tables }: { tables: DiscoveryTable[] }) {
  const { t } = useTranslation();
  return (
    <Table.ScrollContainer minWidth={760}>
      <Table striped highlightOnHover>
        <Table.Thead>
          <Table.Tr>
            <Table.Th>{t('discovery.tables')}</Table.Th>
            <Table.Th>{t('discovery.columns')}</Table.Th>
            <Table.Th>{t('discovery.piiType')}</Table.Th>
            <Table.Th>{t('discovery.confidence')}</Table.Th>
            <Table.Th>{t('discovery.ncaLevel')}</Table.Th>
            <Table.Th>{t('discovery.rowCount')}</Table.Th>
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {tables.flatMap((table) => table.findings.map((finding) => (
            <Table.Tr key={`${table.table_name}-${finding.column_name}-${finding.pii_type}`}>
              <Table.Td><Text fw={600}>{table.table_name}</Text></Table.Td>
              <Table.Td>{finding.column_name}</Table.Td>
              <Table.Td>{finding.pii_type}</Table.Td>
              <Table.Td>
                <Group gap="xs" wrap="nowrap">
                  <Progress value={finding.confidence * 100} size="sm" w={80} />
                  <Text size="sm">{Math.round(finding.confidence * 100)}%</Text>
                </Group>
              </Table.Td>
              <Table.Td>
                <Badge color={NCA_COLORS[finding.nca_level] ?? 'gray'} variant="filled">
                  {finding.nca_level}
                </Badge>
              </Table.Td>
              <Table.Td>{finding.count.toLocaleString('ar-SA')}</Table.Td>
            </Table.Tr>
          )))}
        </Table.Tbody>
      </Table>
    </Table.ScrollContainer>
  );
}
