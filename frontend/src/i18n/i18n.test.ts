import { describe, expect, it } from 'vitest';
import i18n from './index';

describe('i18n', () => {
  it('loads Arabic-first interface strings', () => {
    expect(i18n.language).toBe('ar');
    expect(i18n.t('app.name')).toBe('حماية');
    expect(i18n.t('dashboard.title')).toBe('نظرة عامة');
  });
});
