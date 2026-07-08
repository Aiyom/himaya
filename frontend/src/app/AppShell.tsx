import { BarChart3, Bot, Building2, CreditCard, Database, FileText, Gauge, ListChecks, LogOut, Settings, ShieldCheck, Wrench } from 'lucide-react';
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/auth/AuthProvider';
import { LanguageSwitcher } from '@/components/LanguageSwitcher';
import { ThemeSwitcher } from '@/components/ThemeSwitcher';

const clientLinks = [
  { to: '/', key: 'dashboard', icon: BarChart3 },
  { to: '/discovery', key: 'discovery', icon: Database },
  { to: '/policy', key: 'policy', icon: FileText },
  { to: '/ropa', key: 'ropa', icon: ListChecks },
  { to: '/privacy-ops', key: 'privacyOps', icon: ShieldCheck },
  { to: '/agents', key: 'agents', icon: Bot },
  { to: '/settings', key: 'settings', icon: Settings },
];

export function AppShell() {
  const { t } = useTranslation();
  const { logout } = useAuth();
  const { user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  async function handleLogout() {
    await logout();
    navigate('/login');
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div>
          <div className="brand">{t('app.name')}</div>
          <div className="muted">{t('app.tagline')}</div>
        </div>
        <nav className="nav">
          {(user?.role === 'platform_admin'
            ? [
                { to: '/admin', key: 'admin', icon: Building2 },
                { to: '/admin/plans', key: 'adminPlans', icon: CreditCard },
                { to: '/admin/agents', key: 'adminAgents', icon: Bot },
                { to: '/admin/analytics', key: 'adminAnalytics', icon: Gauge },
                { to: '/admin/settings', key: 'adminSettings', icon: Wrench },
              ]
            : clientLinks
          ).map(({ to, key, icon: Icon }) => (
            <NavLink
              key={key}
              to={to}
              end
              className={({ isActive }) => {
                const companyDetailActive = to === '/admin' && location.pathname.startsWith('/admin/companies/');
                return isActive || companyDetailActive ? 'active' : undefined;
              }}
            >
              <Icon size={17} /> {t(`nav.${key}`)}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-controls">
          <LanguageSwitcher inNavigation />
          <ThemeSwitcher />
          <button type="button" onClick={() => void handleLogout()}>
            <LogOut size={17} /> {t('nav.logout')}
          </button>
        </div>
      </aside>
      <main className="page">
        <Outlet />
      </main>
    </div>
  );
}
