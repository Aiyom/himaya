import '@mantine/core/styles.css';
import '@mantine/notifications/styles.css';
import '@/styles/global.css';
import { DirectionProvider, MantineProvider } from '@mantine/core';
import { ModalsProvider } from '@mantine/modals';
import { Notifications } from '@mantine/notifications';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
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

export function App() {
  return (
    <I18nProvider>
      <DirectionProvider initialDirection="rtl">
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
