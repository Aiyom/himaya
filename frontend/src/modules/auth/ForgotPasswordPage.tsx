import { useState } from 'react';
import { Alert, Button, Center, Container, Paper, Stack, Text, TextInput, Title } from '@mantine/core';
import { useForm } from '@mantine/form';
import { useTranslation } from 'react-i18next';
import { Link } from 'react-router-dom';
import { LanguageSwitcher } from '@/components/LanguageSwitcher';
import { api } from '@/api/client';

export function ForgotPasswordPage() {
  const { t } = useTranslation();
  const [sent, setSent] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const form = useForm({
    initialValues: { email: '' },
    validate: {
      email: (v) => (/\S+@\S+\.\S+/.test(v) ? null : t('auth.errors.invalidEmail')),
    },
  });

  async function handleSubmit(values: typeof form.values) {
    setLoading(true);
    setError('');
    try {
      await api.post('/api/v1/auth/forgot-password', { email: values.email });
      setSent(true);
    } catch {
      setSent(true);
    } finally {
      setLoading(false);
    }
  }

  return (
    <Center mih="100vh" className="auth-page">
      <div className="auth-language-switcher">
        <LanguageSwitcher />
      </div>
      <Container size={440} w="100%">
        <Title ta="center" mb="md">{t('auth.forgotPassword')}</Title>
        <Paper withBorder p={30}>
          {sent ? (
            <Stack>
              <Alert color="green">{t('auth.resetEmailSent')}</Alert>
              <Text ta="center" size="sm">
                <Text component={Link} to="/login" c="himayaGreen" inherit>{t('auth.backToLogin')}</Text>
              </Text>
            </Stack>
          ) : (
            <form noValidate onSubmit={form.onSubmit(handleSubmit)}>
              <Stack>
                {error && <Alert color="red">{error}</Alert>}
                <Text size="sm" c="dimmed">{t('auth.forgotPasswordHint')}</Text>
                <TextInput label={t('auth.email')} type="email" required {...form.getInputProps('email')} />
                <Button type="submit" fullWidth loading={loading}>{t('auth.sendResetLink')}</Button>
                <Text ta="center" size="sm">
                  <Text component={Link} to="/login" c="himayaGreen" inherit>{t('auth.backToLogin')}</Text>
                </Text>
              </Stack>
            </form>
          )}
        </Paper>
      </Container>
    </Center>
  );
}
