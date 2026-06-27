import { Box, Table, Text, Tooltip } from '@mantine/core';
import { useTranslation } from 'react-i18next';
import type { DiscoveryFinding } from '@/api/types';

const NCA_COLORS: Record<number, string> = {
  4: 'rgba(234, 67, 53, {opacity})',
  3: 'rgba(245, 158, 11, {opacity})',
  2: 'rgba(52, 168, 83, {opacity})',
  1: 'rgba(107, 114, 128, {opacity})',
};

function cellColor(level: number, confidence: number) {
  return (NCA_COLORS[level] ?? NCA_COLORS[1]).replace(
    '{opacity}',
    String(0.25 + confidence * 0.7),
  );
}

export function PIIHeatmap({ data }: { data: DiscoveryFinding[] }) {
  const { t } = useTranslation();
  const tables = [...new Set(data.map((item) => item.table_name))];
  const piiTypes = [...new Set(data.map((item) => item.pii_type))];
  const cells = new Map(data.map((item) => [`${item.table_name}:${item.pii_type}`, item]));

  return (
    <Table.ScrollContainer minWidth={600}>
      <Table>
        <Table.Thead>
          <Table.Tr>
            <Table.Th>{t('discovery.tables')}</Table.Th>
            {piiTypes.map((type) => <Table.Th key={type}>{type}</Table.Th>)}
          </Table.Tr>
        </Table.Thead>
        <Table.Tbody>
          {tables.map((table) => (
            <Table.Tr key={table}>
              <Table.Td><Text fw={600}>{table}</Text></Table.Td>
              {piiTypes.map((type) => {
                const cell = cells.get(`${table}:${type}`);
                return (
                  <Table.Td key={type}>
                    {cell ? (
                      <Tooltip label={`${cell.column_name} · ${Math.round(cell.confidence * 100)}%`}>
                        <Box
                          data-heatmap-cell
                          className="heatmap-cell"
                          style={{ backgroundColor: cellColor(cell.nca_level, cell.confidence) }}
                        >
                          <Text size="xs" fw={700}>{cell.nca_level}</Text>
                        </Box>
                      </Tooltip>
                    ) : <Box className="heatmap-cell" />}
                  </Table.Td>
                );
              })}
            </Table.Tr>
          ))}
        </Table.Tbody>
      </Table>
    </Table.ScrollContainer>
  );
}
