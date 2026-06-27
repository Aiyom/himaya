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

export function RegisterPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const { register } = useAuth();
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const form = useForm({
    initialValues: {
      company_name: '',
      full_name: '',
      email: '',
      password: '',
      confirm_password: '',
    },
    validate: {
      company_name: (value) => (value.length >= 2 ? null : t('auth.errors.companyRequired')),
      full_name: (value) => (value.length >= 2 ? null : t('auth.errors.nameRequired')),
      email: (value) => (/\S+@\S+\.\S+/.test(value) ? null : t('auth.errors.invalidEmail')),
      password: (value) => (value.length >= 12 ? null : t('auth.errors.weakPassword')),
      confirm_password: (value, values) => (
        value === values.password ? null : t('auth.errors.passwordMismatch')
      ),
    },
  });

  async function handleRegister(values: typeof form.values) {
    setLoading(true);
    setError('');
    try {
      await register({
        email: values.email,
        password: values.password,
        full_name: values.full_name,
        company_name: values.company_name,
      });
      navigate('/');
    } catch {
      setError(t('auth.errors.registerFailed'));
    } finally {
      setLoading(false);
    }
  }

  return (
    <Center mih="100vh" className="auth-page">
      <div className="auth-language-switcher">
        <LanguageSwitcher />
      </div>
      <Container size={480} w="100%">
        <Title ta="center" mb="md">{t('auth.register')}</Title>
        <Paper withBorder p={30}>
          {error && <Alert color="red" mb="md">{error}</Alert>}
          <form noValidate onSubmit={form.onSubmit(handleRegister)}>
            <Stack>
              <TextInput label={t('auth.companyName')} required {...form.getInputProps('company_name')} />
              <TextInput label={t('auth.fullName')} required {...form.getInputProps('full_name')} />
              <TextInput label={t('auth.email')} type="email" required {...form.getInputProps('email')} />
              <PasswordInput label={t('auth.password')} required {...form.getInputProps('password')} />
              <PasswordInput label={t('auth.confirmPassword')} required {...form.getInputProps('confirm_password')} />
              <Button type="submit" fullWidth loading={loading}>{t('auth.registerButton')}</Button>
            </Stack>
          </form>
          <Text ta="center" mt="md" size="sm">
            <Text component={Link} to="/login" c="himayaGreen" inherit>
              {t('auth.hasAccount')}
            </Text>
          </Text>
        </Paper>
      </Container>
    </Center>
  );
}
