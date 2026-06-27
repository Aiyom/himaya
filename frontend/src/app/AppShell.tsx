import { BarChart3, Bot, Building2, Database, FileText, ListChecks, LogOut, Settings } from 'lucide-react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '@/auth/AuthProvider';
import { LanguageSwitcher } from '@/components/LanguageSwitcher';

const clientLinks = [
  { to: '/', key: 'dashboard', icon: BarChart3 },
  { to: '/discovery', key: 'discovery', icon: Database },
  { to: '/policy', key: 'policy', icon: FileText },
  { to: '/ropa', key: 'ropa', icon: ListChecks },
  { to: '/agents', key: 'agents', icon: Bot },
  { to: '/settings', key: 'settings', icon: Settings },
];

export function AppShell() {
  const { t } = useTranslation();
  const { logout } = useAuth();
  const { user } = useAuth();
  const navigate = useNavigate();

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
            ? [{ to: '/admin', key: 'admin', icon: Building2 }]
            : clientLinks
          ).map(({ to, key, icon: Icon }) => (
            <NavLink key={key} to={to}>
              <Icon size={17} /> {t(`nav.${key}`)}
            </NavLink>
          ))}
          <LanguageSwitcher inNavigation />
          <button type="button" onClick={() => void handleLogout()}>
            <LogOut size={17} /> {t('nav.logout')}
          </button>
        </nav>
      </aside>
      <main className="page">
        <Outlet />
      </main>
    </div>
  );
}
