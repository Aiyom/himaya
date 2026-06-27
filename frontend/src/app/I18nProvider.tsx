import { useEffect, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import '@/i18n';

export function I18nProvider({ children }: { children: ReactNode }) {
  const { i18n } = useTranslation();

  useEffect(() => {
    function syncDocumentLanguage(language: string) {
      const code = language.split('-')[0];
      document.documentElement.lang = code;
      document.documentElement.dir = code === 'ar' ? 'rtl' : 'ltr';
    }

    syncDocumentLanguage(i18n.resolvedLanguage ?? i18n.language);
    i18n.on('languageChanged', syncDocumentLanguage);
    return () => i18n.off('languageChanged', syncDocumentLanguage);
  }, [i18n]);

  return children;
}
