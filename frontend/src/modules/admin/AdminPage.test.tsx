import { screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';

import i18n from '@/i18n';
import { renderWithProviders } from '@/test-utils';

vi.mock('@/auth/AuthProvider', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/auth/AuthProvider')>();
  return {
    ...actual,
    useAuth: () => ({ user: { role: 'platform_admin' } }),
  };
});

vi.mock('@/hooks/useApi', () => ({
  useApiQuery: (_key: string[], url: string) => (
    url === '/api/v1/admin/overview'
      ? {
          data: {
            totals: {
              companies: 3,
              scanned_companies: 3,
              active_agents: 3,
              findings: 17,
              high_risk_findings: 10,
            },
            companies: [
              {
                id: 'company-1',
                name: 'Search Data',
                is_active: true,
                users_count: 1,
                agents_count: 1,
                active_agents: 1,
                scans_count: 1,
                last_scan_at: '2026-06-27T12:00:00Z',
                findings_count: 16,
                high_risk_findings: 10,
                affected_tables: 2,
                matched_values: 91,
                compliance_score: 35,
                status: 'critical',
              },
            ],
          },
          isLoading: false,
          isError: false,
          isFetching: false,
          refetch: vi.fn(),
        }
      : { data: undefined, isLoading: false, isError: false }
  ),
}));

describe('AdminPage', () => {
  it('renders cross-company platform overview', async () => {
    await i18n.changeLanguage('ar');
    const { AdminPage } = await import('./AdminPage');
    renderWithProviders(<AdminPage />);
    expect(screen.getByText('إشراف الشركات')).toBeInTheDocument();
    expect(screen.getByText('Search Data')).toBeInTheDocument();
    expect(screen.getByText('حرج')).toBeInTheDocument();
  });
});
