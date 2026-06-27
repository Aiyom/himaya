import type { ReactNode } from 'react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { renderHook, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';

vi.mock('@/api/client', () => ({
  api: {
    get: vi.fn().mockResolvedValue({
      data: { data: [{ id: 1, name: 'Test' }], error: null, meta: null },
    }),
  },
}));

describe('useApiQuery', () => {
  it('returns the wrapped API data', async () => {
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const wrapper = ({ children }: { children: ReactNode }) => (
      <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
    );
    const { useApiQuery } = await import('./useApi');
    const { result } = renderHook(
      () => useApiQuery<{ id: number; name: string }[]>(['test'], '/api/v1/test'),
      { wrapper },
    );
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data).toEqual([{ id: 1, name: 'Test' }]);
  });
});
