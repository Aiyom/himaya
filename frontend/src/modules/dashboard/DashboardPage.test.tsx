import { screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import '@/i18n';
import { renderWithProviders } from '@/test-utils';

vi.mock('@/hooks/useApi', () => ({
  useApiQuery: () => ({
    data: {
      total_scans: 12,
      pii_found: 47,
      compliance_score: 72.5,
      agents_connected: 3,
      high_risk_findings: 4,
    },
    refetch: vi.fn(),
  }),
}));

describe('DashboardPage', () => {
  it('renders Arabic overview statistics', async () => {
    const { DashboardPage } = await import('./DashboardPage');
    renderWithProviders(<DashboardPage />);
    expect(screen.getByText('نظرة عامة')).toBeInTheDocument();
    expect(screen.getByText('12')).toBeInTheDocument();
    expect(screen.getByText('47')).toBeInTheDocument();
    expect(screen.getByText('72.5%')).toBeInTheDocument();
  });
});
