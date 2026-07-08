import { Badge, Button, PasswordInput, TextInput, Title } from '@mantine/core';
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useApiMutation, useApiQuery } from '@/hooks/useApi';

type Profile = {
  id: string;
  email: string;
  full_name: string;
  role: string;
  mfa_enabled: boolean;
};

type MfaSetupResponse = {
  secret: string;
  otpauth_uri: string;
};

export function SettingsPage() {
  const { t } = useTranslation();
  const { data: profile, refetch } = useApiQuery<Profile>(['profile'], '/api/v1/auth/profile');

  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [pwSuccess, setPwSuccess] = useState(false);
  const [pwError, setPwError] = useState('');

  const changePwMutation = useApiMutation<{ message: string }, { current_password: string; new_password: string }>(
    '/api/v1/auth/change-password',
    'post',
    {
      onSuccess: () => {
        setPwSuccess(true);
        setPwError('');
        setCurrentPassword('');
        setNewPassword('');
        setConfirmPassword('');
      },
      onError: (err) => {
        setPwError(err.message);
        setPwSuccess(false);
      },
    },
  );

  const [mfaSecret, setMfaSecret] = useState<MfaSetupResponse | null>(null);
  const [mfaCode, setMfaCode] = useState('');
  const [mfaError, setMfaError] = useState('');
  const [mfaDisablePassword, setMfaDisablePassword] = useState('');
  const [mfaDisableCode, setMfaDisableCode] = useState('');

  const setupMfaMutation = useApiMutation<MfaSetupResponse, Record<string, never>>(
    '/api/v1/auth/mfa/setup',
    'post',
    {
      onSuccess: (data) => {
        setMfaSecret(data);
        setMfaError('');
      },
    },
  );

  const enableMfaMutation = useApiMutation<{ message: string }, { code: string }>(
    '/api/v1/auth/mfa/enable',
    'post',
    {
      onSuccess: () => {
        setMfaSecret(null);
        setMfaCode('');
        setMfaError('');
        void refetch();
      },
      onError: (err) => setMfaError(err.message),
    },
  );

  const disableMfaMutation = useApiMutation<{ message: string }, { password: string; code: string }>(
    '/api/v1/auth/mfa/disable',
    'post',
    {
      onSuccess: () => {
        setMfaDisablePassword('');
        setMfaDisableCode('');
        setMfaError('');
        void refetch();
      },
      onError: (err) => setMfaError(err.message),
    },
  );

  function handleChangePassword(e: React.FormEvent) {
    e.preventDefault();
    setPwSuccess(false);
    if (newPassword !== confirmPassword) {
      setPwError(t('auth.errors.passwordMismatch'));
      return;
    }
    if (newPassword.length < 12) {
      setPwError(t('auth.errors.weakPassword'));
      return;
    }
    changePwMutation.mutate({ current_password: currentPassword, new_password: newPassword });
  }

  return (
    <>
      <Title order={2}>{t('settings.title')}</Title>
      <div className="grid two-column" style={{ marginTop: 16 }}>
        <div className="card form">
          <Title order={3}>{t('settings.profile')}</Title>
          {profile && (
            <>
              <TextInput label={t('settings.email')} value={profile.email} readOnly />
              <TextInput label={t('settings.fullName')} value={profile.full_name} readOnly />
              <TextInput label={t('settings.role')} value={profile.role} readOnly />
            </>
          )}
        </div>

        <form className="card form" onSubmit={handleChangePassword}>
          <Title order={3}>{t('settings.changePassword')}</Title>
          <PasswordInput
            label={t('settings.currentPassword')}
            value={currentPassword}
            onChange={(e) => setCurrentPassword(e.currentTarget.value)}
          />
          <PasswordInput
            label={t('settings.newPassword')}
            value={newPassword}
            onChange={(e) => setNewPassword(e.currentTarget.value)}
          />
          <PasswordInput
            label={t('settings.confirmNewPassword')}
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.currentTarget.value)}
          />
          {pwError && <p style={{ color: 'var(--color-danger)' }}>{pwError}</p>}
          {pwSuccess && <p style={{ color: 'var(--color-success, green)' }}>{t('settings.passwordChanged')}</p>}
          <Button type="submit" loading={changePwMutation.isPending}>{t('settings.save')}</Button>
        </form>

        <div className="card form">
          <Title order={3}>{t('settings.mfa')}</Title>
          {profile?.mfa_enabled ? (
            <>
              <Badge color="green" size="lg">{t('settings.mfaEnabled')}</Badge>
              <PasswordInput
                label={t('settings.currentPassword')}
                value={mfaDisablePassword}
                onChange={(e) => setMfaDisablePassword(e.currentTarget.value)}
              />
              <TextInput
                label={t('settings.enterCode')}
                value={mfaDisableCode}
                onChange={(e) => setMfaDisableCode(e.currentTarget.value)}
                maxLength={6}
                style={{ direction: 'ltr' }}
              />
              {mfaError && <p style={{ color: 'var(--color-danger)' }}>{mfaError}</p>}
              <Button
                color="red"
                variant="light"
                onClick={() => disableMfaMutation.mutate({ password: mfaDisablePassword, code: mfaDisableCode })}
                loading={disableMfaMutation.isPending}
                style={{ marginTop: 12 }}
              >
                {t('settings.disableMfa')}
              </Button>
            </>
          ) : mfaSecret ? (
            <>
              <p>{t('settings.scanQr')}</p>
              <TextInput value={mfaSecret.otpauth_uri} readOnly style={{ direction: 'ltr' }} />
              <TextInput
                label={t('settings.enterCode')}
                value={mfaCode}
                onChange={(e) => setMfaCode(e.currentTarget.value)}
                maxLength={6}
                style={{ direction: 'ltr' }}
              />
              {mfaError && <p style={{ color: 'var(--color-danger)' }}>{mfaError}</p>}
              <Button
                onClick={() => enableMfaMutation.mutate({ code: mfaCode })}
                loading={enableMfaMutation.isPending}
              >
                {t('settings.confirm')}
              </Button>
            </>
          ) : (
            <>
              <Badge color="gray" size="lg">{t('settings.mfaDisabled')}</Badge>
              <Button
                variant="light"
                onClick={() => setupMfaMutation.mutate({})}
                loading={setupMfaMutation.isPending}
                style={{ marginTop: 12 }}
              >
                {t('settings.enableMfa')}
              </Button>
            </>
          )}
        </div>
      </div>
    </>
  );
}
