import { screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import '@/i18n';
import { renderWithProviders } from '@/test-utils';

vi.mock('@/hooks/useApi', () => ({
  useApiQuery: () => ({
    data: {
      company: { name: 'Search Data', schema_name: 'tenant_search' },
      summary: {
        score: 42.3,
        total_findings: 31,
        failed_findings: 21,
        critical_findings: 11,
        manual_findings: 2,
        pending_remediations: 21,
        online_agents: 1,
      },
      latest_report: {
        id: 'report-1',
        score_percent: 42.3,
        passed_controls: 11,
        failed_controls: 15,
        manual_controls: 3,
        framework_scores: [{ framework: 'Saudi PDPL', total_controls: 6, automatable: 5, manual: 1, passed: 2, failed: 3, score_percent: 40 }],
        created_at: '2026-06-27T12:00:00Z',
      },
      history: [],
      findings: [],
      events: [],
      heartbeats: [{ id: 'beat-1', metrics: { database_reachable: true, rules_enabled: 7 }, created_at: '2026-06-27T12:00:00Z' }],
      agents: [{ id: 'agent-1', name: 'Primary', is_active: true, is_online: true, last_heartbeat_at: '2026-06-27T12:00:00Z', last_scan_at: '2026-06-27T12:00:00Z' }],
      remediations: [],
    },
    isLoading: false,
    isError: false,
    isFetching: false,
    refetch: vi.fn(),
  }),
}));

describe('DashboardPage', () => {
  it('renders Arabic security command center', async () => {
    const { DashboardPage } = await import('./DashboardPage');
    renderWithProviders(<DashboardPage />);
    expect(screen.getByText('نظرة عامة')).toBeInTheDocument();
    expect(screen.getByText('Search Data')).toBeInTheDocument();
    expect(screen.getAllByText('42.3%').length).toBeGreaterThan(0);
    expect(screen.getByText('31 ضابطاً', { exact: false })).toBeInTheDocument();
  });
});
