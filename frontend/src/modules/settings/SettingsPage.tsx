import { Title } from '@mantine/core';
import { useTranslation } from 'react-i18next';

export function SettingsPage() {
  const { t } = useTranslation();
  return (
    <>
      <Title order={2}>{t('settings.title')}</Title>
      <div className="grid stats" style={{ marginTop: 16 }}>
        <div className="card"><strong>{t('settings.agentManagement')}</strong><p className="muted">agent-api/v1</p></div>
        <div className="card"><strong>{t('settings.profile')}</strong><p className="muted">MFA / SSO</p></div>
      </div>
    </>
  );
}
