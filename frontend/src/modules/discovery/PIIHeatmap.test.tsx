import { screen } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import '@/i18n';
import { renderWithProviders } from '@/test-utils';
import { PIIHeatmap } from './components/PIIHeatmap';

const findings = [
  {
    table_name: 'public.customers',
    column_name: 'national_id',
    pii_type: 'saudi_national_id',
    count: 100,
    nca_level: 4,
    confidence: 0.92,
    sample_detected: true,
  },
];

describe('PIIHeatmap', () => {
  it('renders matrix cells and table names', () => {
    const { container } = renderWithProviders(<PIIHeatmap data={findings} />);
    expect(screen.getByText('public.customers')).toBeInTheDocument();
    expect(container.querySelectorAll('[data-heatmap-cell]')).toHaveLength(1);
  });
});
