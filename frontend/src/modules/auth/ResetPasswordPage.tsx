import { useState } from 'react';
import { Alert, Button, Center, Container, Paper, PasswordInput, Stack, Text, Title } from '@mantine/core';
import { useForm } from '@mantine/form';
import { useTranslation } from 'react-i18next';
import { Link, useSearchParams } from 'react-router-dom';
import { LanguageSwitcher } from '@/components/LanguageSwitcher';
import { api } from '@/api/client';

export function ResetPasswordPage() {
  const { t } = useTranslation();
  const [params] = useSearchParams();
  const token = params.get('token') ?? '';
  const [done, setDone] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const form = useForm({
    initialValues: { password: '', confirmPassword: '' },
    validate: {
      password: (v) => (v.length >= 12 ? null : t('auth.errors.weakPassword')),
      confirmPassword: (v, values) => (v === values.password ? null : t('auth.errors.passwordMismatch')),
    },
  });

  async function handleSubmit(values: typeof form.values) {
    setLoading(true);
    setError('');
    try {
      await api.post('/api/v1/auth/reset-password', { token, new_password: values.password });
      setDone(true);
    } catch {
      setError(t('auth.errors.resetFailed'));
    } finally {
      setLoading(false);
    }
  }

  if (!token) {
    return (
      <Center mih="100vh" className="auth-page">
        <Container size={440} w="100%">
          <Paper withBorder p={30}>
            <Alert color="red">{t('auth.errors.invalidResetLink')}</Alert>
            <Text ta="center" mt="md" size="sm">
              <Text component={Link} to="/login" c="himayaGreen" inherit>{t('auth.backToLogin')}</Text>
            </Text>
          </Paper>
        </Container>
      </Center>
    );
  }

  return (
    <Center mih="100vh" className="auth-page">
      <div className="auth-language-switcher">
        <LanguageSwitcher />
      </div>
      <Container size={440} w="100%">
        <Title ta="center" mb="md">{t('auth.resetPassword')}</Title>
        <Paper withBorder p={30}>
          {done ? (
            <Stack>
              <Alert color="green">{t('auth.passwordResetSuccess')}</Alert>
              <Text ta="center" size="sm">
                <Text component={Link} to="/login" c="himayaGreen" inherit>{t('auth.backToLogin')}</Text>
              </Text>
            </Stack>
          ) : (
            <form noValidate onSubmit={form.onSubmit(handleSubmit)}>
              <Stack>
                {error && <Alert color="red">{error}</Alert>}
                <PasswordInput label={t('auth.newPassword')} required {...form.getInputProps('password')} />
                <PasswordInput label={t('auth.confirmNewPassword')} required {...form.getInputProps('confirmPassword')} />
                <Button type="submit" fullWidth loading={loading}>{t('auth.resetPasswordButton')}</Button>
              </Stack>
            </form>
          )}
        </Paper>
      </Container>
    </Center>
  );
}
