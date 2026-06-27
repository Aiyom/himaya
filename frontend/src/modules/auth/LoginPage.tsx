import { useState } from 'react';
import {
  Alert,
  Button,
  Center,
  Container,
  Paper,
  PasswordInput,
  Stack,
  Text,
  TextInput,
  Title,
} from '@mantine/core';
import { useForm } from '@mantine/form';
import { useTranslation } from 'react-i18next';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '@/auth/AuthProvider';
import { LanguageSwitcher } from '@/components/LanguageSwitcher';

export function LoginPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { login, verifyMfa } = useAuth();
  const [error, setError] = useState('');
  const [showMfa, setShowMfa] = useState(false);
  const [loading, setLoading] = useState(false);
  const form = useForm({
    initialValues: { email: '', password: '' },
    validate: {
      email: (value) => (/\S+@\S+\.\S+/.test(value) ? null : t('auth.errors.invalidEmail')),
      password: (value) => (value ? null : t('auth.errors.passwordRequired')),
    },
  });
  const mfaForm = useForm({
    initialValues: { code: '' },
    validate: {
      code: (value) => (/^\d{6}$/.test(value) ? null : t('auth.errors.invalidMfa')),
    },
  });

  async function handleLogin(values: typeof form.values) {
    setLoading(true);
    setError('');
    try {
      const result = await login(values.email, values.password);
      if (result.requiresMfa) setShowMfa(true);
      else navigate('/');
    } catch {
      setError(t('auth.errors.loginFailed'));
    } finally {
      setLoading(false);
    }
  }

  async function handleMfa(values: typeof mfaForm.values) {
    setLoading(true);
    setError('');
    try {
      await verifyMfa(values.code);
      navigate('/');
    } catch {
      setError(t('auth.errors.mfaFailed'));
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
        <Title ta="center" mb="md">{t('auth.login')}</Title>
        <Paper withBorder p={30}>
          {error && <Alert color="red" mb="md">{error}</Alert>}
          {!showMfa ? (
            <form noValidate onSubmit={form.onSubmit(handleLogin)}>
              <Stack>
                <TextInput label={t('auth.email')} type="email" required {...form.getInputProps('email')} />
                <PasswordInput label={t('auth.password')} required {...form.getInputProps('password')} />
                <Button type="submit" fullWidth loading={loading}>{t('auth.loginButton')}</Button>
              </Stack>
            </form>
          ) : (
            <form noValidate onSubmit={mfaForm.onSubmit(handleMfa)}>
              <Stack>
                <Text>{t('auth.mfa.title')}</Text>
                <TextInput label={t('auth.mfa.code')} inputMode="numeric" maxLength={6} required {...mfaForm.getInputProps('code')} />
                <Button type="submit" fullWidth loading={loading}>{t('auth.mfa.verify')}</Button>
              </Stack>
            </form>
          )}
          <Text ta="center" mt="md" size="sm">
            <Text component={Link} to="/forgot-password" c="dimmed" inherit>
              {t('auth.forgotPassword')}
            </Text>
          </Text>
          <Text ta="center" mt="xs" size="sm">
            <Text component={Link} to="/register" c="himayaGreen" inherit>
              {t('auth.noAccount')}
            </Text>
          </Text>
        </Paper>
      </Container>
    </Center>
  );
}
