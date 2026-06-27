import { describe, expect, it } from 'vitest';
import i18n from './index';

describe('i18n', () => {
  it('loads Arabic-first interface strings', () => {
    expect(i18n.language).toBe('ar');
    expect(i18n.t('app.name')).toBe('حماية');
    expect(i18n.t('dashboard.title')).toBe('نظرة عامة');
  });

  it('loads Russian interface strings', async () => {
    await i18n.changeLanguage('ru');
    expect(i18n.t('auth.login')).toBe('Вход');
    expect(i18n.t('nav.discovery')).toBe('Поиск данных');
    await i18n.changeLanguage('ar');
  });
});
