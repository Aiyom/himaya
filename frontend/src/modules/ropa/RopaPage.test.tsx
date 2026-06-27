import { screen } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import '@/i18n';
import { renderWithProviders } from '@/test-utils';

vi.mock('@/hooks/useApi', () => ({
  useApiQuery: () => ({
    data: [{
      id: '1',
      name: 'خدمة العملاء',
      purpose: 'دعم العملاء',
      legal_basis: 'الموافقة',
      data_categories: ['رقم الجوال'],
      recipients: [],
      retention_period: '3 سنوات',
    }],
  }),
  useApiMutation: () => ({
    mutate: vi.fn(),
    isPending: false,
  }),
}));

describe('RopaPage', () => {
  it('renders activities and the add form', async () => {
    const { RopaPage } = await import('./RopaPage');
    renderWithProviders(<RopaPage />);
    expect(screen.getByText('سجل أنشطة المعالجة')).toBeInTheDocument();
    expect(screen.getByText('خدمة العملاء')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'حفظ' })).toBeInTheDocument();
  });
});
