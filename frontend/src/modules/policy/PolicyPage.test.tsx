import { screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import '@/i18n';
import { renderWithProviders } from '@/test-utils';

vi.mock('@/hooks/useApi', () => ({
  useApiMutation: () => ({
    mutate: vi.fn(),
    isPending: false,
    data: null,
  }),
  useApiQuery: () => ({
    data: [],
    refetch: vi.fn(),
  }),
}));

describe('PolicyPage', () => {
  it('renders the Arabic policy generator form', async () => {
    const { PolicyPage } = await import('./PolicyPage');
    renderWithProviders(<PolicyPage />);
    expect(screen.getByRole('heading', { name: 'مولد السياسات' })).toBeInTheDocument();
    expect(screen.getByLabelText('اسم الشركة')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'توليد' })).toBeInTheDocument();
  });
});
