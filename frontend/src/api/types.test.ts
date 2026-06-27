import { describe, expect, it } from 'vitest';
import { isApiError } from './types';

describe('API response types', () => {
  it('distinguishes successful and failed responses', () => {
    expect(isApiError({ data: null, error: { code: 'NOT_FOUND', message: 'Missing' }, meta: null })).toBe(true);
    expect(isApiError({ data: { id: 1 }, error: null, meta: null })).toBe(false);
  });
});
