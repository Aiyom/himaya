import { screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import '@/i18n';
import { renderWithProviders } from '@/test-utils';

vi.mock('@/hooks/useApi', () => ({
  useApiQuery: () => ({
    data: {
      scan_id: 'scan-1',
      source_type: 'postgresql',
      source_name: 'PostgreSQL 16',
      findings_count: 1,
      tables: [{
        table_name: 'public.customers',
        row_count: 12400,
        findings: [{
          table_name: 'public.customers',
          column_name: 'phone',
          pii_type: 'phone_sa',
          count: 11000,
          nca_level: 3,
          confidence: 0.85,
          sample_detected: true,
        }],
      }],
    },
    isLoading: false,
  }),
}));

describe('DiscoveryPage', () => {
  it('renders the scan results table with NCA data', async () => {
    const { DiscoveryPage } = await import('./DiscoveryPage');
    renderWithProviders(<DiscoveryPage />);
    expect(screen.getByText('اكتشاف البيانات الشخصية')).toBeInTheDocument();
    expect(screen.getAllByText('public.customers')).not.toHaveLength(0);
    expect(screen.getByText('phone')).toBeInTheDocument();
    expect(screen.getByText('85%')).toBeInTheDocument();
  });
});
