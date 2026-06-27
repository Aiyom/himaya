import { screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import '@/i18n';
import { renderWithProviders } from '@/test-utils';
import { LoginPage } from './LoginPage';
import { RegisterPage } from './RegisterPage';

const login = vi.fn();
const register = vi.fn();

vi.mock('@/auth/AuthProvider', () => ({
  useAuth: () => ({
    login,
    register,
    verifyMfa: vi.fn(),
  }),
}));

describe('authentication pages', () => {
  beforeEach(() => {
    login.mockReset();
    register.mockReset();
  });

  it('renders Arabic login fields and validates email', async () => {
    renderWithProviders(<LoginPage />);
    expect(screen.getByRole('heading', { name: 'تسجيل الدخول' })).toBeInTheDocument();
    await userEvent.type(screen.getByLabelText(/البريد الإلكتروني/), 'invalid');
    await userEvent.click(screen.getByRole('button', { name: 'دخول' }));
    expect(screen.getByText('البريد الإلكتروني غير صالح')).toBeInTheDocument();
  });

  it('renders company and password confirmation fields', () => {
    renderWithProviders(<RegisterPage />);
    expect(screen.getByLabelText(/اسم الشركة/)).toBeInTheDocument();
    expect(screen.getByLabelText(/تأكيد كلمة المرور/)).toBeInTheDocument();
  });
});
