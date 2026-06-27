import '@mantine/core/styles.css';
import '@mantine/notifications/styles.css';
import '@/styles/global.css';
import { DirectionProvider, MantineProvider, useDirection } from '@mantine/core';
import { ModalsProvider } from '@mantine/modals';
import { Notifications } from '@mantine/notifications';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { RouterProvider } from 'react-router-dom';
import { AuthProvider } from '@/auth/AuthProvider';
import { theme } from '@/styles/theme';
import { I18nProvider } from './I18nProvider';
import { router } from './routes';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

function DirectionSync() {
  const { i18n } = useTranslation();
  const { setDirection } = useDirection();

  useEffect(() => {
    const syncDirection = (language: string) => setDirection(language.startsWith('ar') ? 'rtl' : 'ltr');
    syncDirection(i18n.resolvedLanguage ?? i18n.language);
    i18n.on('languageChanged', syncDirection);
    return () => i18n.off('languageChanged', syncDirection);
  }, [i18n, setDirection]);

  return null;
}

export function App() {
  return (
    <I18nProvider>
      <DirectionProvider initialDirection="rtl">
        <DirectionSync />
        <MantineProvider theme={theme} defaultColorScheme="light">
          <Notifications position="top-left" />
          <ModalsProvider>
            <QueryClientProvider client={queryClient}>
              <AuthProvider>
                <RouterProvider router={router} />
              </AuthProvider>
            </QueryClientProvider>
          </ModalsProvider>
        </MantineProvider>
      </DirectionProvider>
    </I18nProvider>
  );
}
