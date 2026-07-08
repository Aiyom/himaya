import { Text, Title } from '@mantine/core';
import { Gauge } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { Navigate } from 'react-router-dom';
import { useAuth } from '@/auth/AuthProvider';

export function AdminAnalyticsPage() {
  const { t } = useTranslation();
  const { user } = useAuth();

  if (user?.role !== 'platform_admin') return <Navigate to="/" replace />;

  return (
    <div className="admin-console">
      <header className="console-header animate-in">
        <div>
          <div className="console-eyebrow"><Gauge size={15} /> {t('admin.analyticsPage.title')}</div>
          <Title order={1}>{t('admin.analyticsPage.title')}</Title>
          <Text c="dimmed">{t('admin.analyticsPage.subtitle')}</Text>
        </div>
      </header>
      <div className="placeholder-section animate-in delay-1">
        <Gauge size={48} className="placeholder-icon" />
        <Text size="lg" fw={600}>{t('admin.plansPage.comingSoon')}</Text>
      </div>
    </div>
  );
}
