import { lazy, Suspense } from 'react';
import type { ReactNode } from 'react';
import { createBrowserRouter } from 'react-router-dom';
import { AppShell } from './AppShell';
import { ProtectedRoute } from './ProtectedRoute';

const LoginPage = lazy(() => import('@/modules/auth/LoginPage').then(({ LoginPage }) => ({ default: LoginPage })));
const RegisterPage = lazy(() => import('@/modules/auth/RegisterPage').then(({ RegisterPage }) => ({ default: RegisterPage })));
const DashboardPage = lazy(() => import('@/modules/dashboard/DashboardPage').then(({ DashboardPage }) => ({ default: DashboardPage })));
const DiscoveryPage = lazy(() => import('@/modules/discovery/DiscoveryPage').then(({ DiscoveryPage }) => ({ default: DiscoveryPage })));
const PolicyPage = lazy(() => import('@/modules/policy/PolicyPage').then(({ PolicyPage }) => ({ default: PolicyPage })));
const RopaPage = lazy(() => import('@/modules/ropa/RopaPage').then(({ RopaPage }) => ({ default: RopaPage })));
const SettingsPage = lazy(() => import('@/modules/settings/SettingsPage').then(({ SettingsPage }) => ({ default: SettingsPage })));

function loadPage(element: ReactNode) {
  return <Suspense fallback={<div className="page-loading">جار التحميل</div>}>{element}</Suspense>;
}

export const router = createBrowserRouter([
  { path: '/login', element: loadPage(<LoginPage />) },
  { path: '/register', element: loadPage(<RegisterPage />) },
  {
    element: <ProtectedRoute />,
    children: [
      {
        element: <AppShell />,
        children: [
          { path: '/', element: loadPage(<DashboardPage />) },
          { path: '/discovery', element: loadPage(<DiscoveryPage />) },
          { path: '/policy', element: loadPage(<PolicyPage />) },
          { path: '/ropa', element: loadPage(<RopaPage />) },
          { path: '/settings', element: loadPage(<SettingsPage />) },
        ],
      },
    ],
  },
]);
