import { lazy, Suspense } from 'react';
import type { ReactNode } from 'react';
import { createBrowserRouter } from 'react-router-dom';
import { Navigate } from 'react-router-dom';
import { useAuth } from '@/auth/AuthProvider';
import { AppShell } from './AppShell';
import { ProtectedRoute } from './ProtectedRoute';

const LoginPage = lazy(() => import('@/modules/auth/LoginPage').then(({ LoginPage }) => ({ default: LoginPage })));
const RegisterPage = lazy(() => import('@/modules/auth/RegisterPage').then(({ RegisterPage }) => ({ default: RegisterPage })));
const ForgotPasswordPage = lazy(() => import('@/modules/auth/ForgotPasswordPage').then(({ ForgotPasswordPage }) => ({ default: ForgotPasswordPage })));
const ResetPasswordPage = lazy(() => import('@/modules/auth/ResetPasswordPage').then(({ ResetPasswordPage }) => ({ default: ResetPasswordPage })));
const DashboardPage = lazy(() => import('@/modules/dashboard/DashboardPage').then(({ DashboardPage }) => ({ default: DashboardPage })));
const DiscoveryPage = lazy(() => import('@/modules/discovery/DiscoveryPage').then(({ DiscoveryPage }) => ({ default: DiscoveryPage })));
const PolicyPage = lazy(() => import('@/modules/policy/PolicyPage').then(({ PolicyPage }) => ({ default: PolicyPage })));
const RopaPage = lazy(() => import('@/modules/ropa/RopaPage').then(({ RopaPage }) => ({ default: RopaPage })));
const PrivacyOpsPage = lazy(() => import('@/modules/privacy/PrivacyOpsPage').then(({ PrivacyOpsPage }) => ({ default: PrivacyOpsPage })));
const SettingsPage = lazy(() => import('@/modules/settings/SettingsPage').then(({ SettingsPage }) => ({ default: SettingsPage })));
const AgentsPage = lazy(() => import('@/modules/agents/AgentsPage').then(({ AgentsPage }) => ({ default: AgentsPage })));
const AdminPage = lazy(() => import('@/modules/admin/AdminPage').then(({ AdminPage }) => ({ default: AdminPage })));
const CompanyDetailPage = lazy(() => import('@/modules/admin/CompanyDetailPage').then(({ CompanyDetailPage }) => ({ default: CompanyDetailPage })));
const PlansPage = lazy(() => import('@/modules/admin/PlansPage').then(({ PlansPage }) => ({ default: PlansPage })));
const AdminAgentsPage = lazy(() => import('@/modules/admin/AdminAgentsPage').then(({ AdminAgentsPage }) => ({ default: AdminAgentsPage })));
const AdminAnalyticsPage = lazy(() => import('@/modules/admin/AdminAnalyticsPage').then(({ AdminAnalyticsPage }) => ({ default: AdminAnalyticsPage })));
const AdminSettingsPage = lazy(() => import('@/modules/admin/AdminSettingsPage').then(({ AdminSettingsPage }) => ({ default: AdminSettingsPage })));
const SecurityEventsPage = lazy(() => import('@/modules/security/SecurityEventsPage').then(({ SecurityEventsPage }) => ({ default: SecurityEventsPage })));

function loadPage(element: ReactNode) {
  return <Suspense fallback={<div className="page-loading">جار التحميل</div>}>{element}</Suspense>;
}

function RoleLanding() {
  const { user } = useAuth();
  if (user?.role === 'platform_admin') return <Navigate to="/admin" replace />;
  return loadPage(<DashboardPage />);
}

export const router = createBrowserRouter([
  { path: '/login', element: loadPage(<LoginPage />) },
  { path: '/register', element: loadPage(<RegisterPage />) },
  { path: '/forgot-password', element: loadPage(<ForgotPasswordPage />) },
  { path: '/reset-password', element: loadPage(<ResetPasswordPage />) },
  {
    element: <ProtectedRoute />,
    children: [
      { path: '/admin/companies/:id', element: loadPage(<CompanyDetailPage />) },
      {
        element: <AppShell />,
        children: [
          { path: '/', element: <RoleLanding /> },
          { path: '/admin', element: loadPage(<AdminPage />) },
          { path: '/admin/plans', element: loadPage(<PlansPage />) },
          { path: '/admin/agents', element: loadPage(<AdminAgentsPage />) },
          { path: '/admin/analytics', element: loadPage(<AdminAnalyticsPage />) },
          { path: '/admin/security-events', element: loadPage(<SecurityEventsPage />) },
          { path: '/admin/settings', element: loadPage(<AdminSettingsPage />) },
          { path: '/discovery', element: loadPage(<DiscoveryPage />) },
          { path: '/policy', element: loadPage(<PolicyPage />) },
          { path: '/ropa', element: loadPage(<RopaPage />) },
          { path: '/privacy-ops', element: loadPage(<PrivacyOpsPage />) },
          { path: '/security-events', element: loadPage(<SecurityEventsPage />) },
          { path: '/settings', element: loadPage(<SettingsPage />) },
          { path: '/agents', element: loadPage(<AgentsPage />) },
        ],
      },
    ],
  },
]);
