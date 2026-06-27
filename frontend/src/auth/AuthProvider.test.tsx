import type { ReactNode } from 'react';
import { renderHook, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';

vi.mock('@/api/client', () => ({
  getApi: vi.fn().mockRejectedValue(new Error('unauthorized')),
  postApi: vi.fn(),
  setAccessToken: vi.fn(),
}));

describe('AuthProvider', () => {
  it('starts unauthenticated after session check', async () => {
    const { AuthProvider, useAuth } = await import('./AuthProvider');
    const wrapper = ({ children }: { children: ReactNode }) => (
      <AuthProvider>{children}</AuthProvider>
    );
    const { result } = renderHook(() => useAuth(), { wrapper });
    await waitFor(() => expect(result.current.isLoading).toBe(false));
    expect(result.current.isAuthenticated).toBe(false);
    expect(result.current.user).toBeNull();
  });
});
