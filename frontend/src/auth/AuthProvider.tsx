import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';
import { getApi, postApi, setAccessToken } from '@/api/client';

export type User = {
  id?: string;
  user_id?: string;
  email?: string;
  full_name?: string;
  role: string;
  tenant_schema?: string;
  mfa_enabled?: boolean;
};

export type RegisterData = {
  email: string;
  password: string;
  full_name: string;
  company_name: string;
};

type AuthContextValue = {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<{ requiresMfa: boolean }>;
  verifyMfa: (code: string) => Promise<void>;
  register: (data: RegisterData) => Promise<void>;
  logout: () => Promise<void>;
};

type AuthResponse = {
  access_token?: string;
  user?: User;
  requires_mfa?: boolean;
  mfa_token?: string;
};

type RefreshResponse = {
  access_token: string;
  token_type?: string;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [mfaToken, setMfaToken] = useState<string | null>(null);

  const checkAuth = useCallback(async () => {
    try {
      const refreshed = await postApi<RefreshResponse, Record<string, never>>('/api/v1/auth/refresh', {});
      setAccessToken(refreshed.access_token);
      setUser(await getApi<User>('/api/v1/auth/me'));
    } catch {
      setAccessToken(null);
      setUser(null);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void checkAuth();
  }, [checkAuth]);

  const value = useMemo<AuthContextValue>(() => ({
    user,
    isAuthenticated: user !== null,
    isLoading,
    async login(email, password) {
      const data = await postApi<AuthResponse, { email: string; password: string }>(
        '/api/v1/auth/login',
        { email, password },
      );
      if (data.requires_mfa && data.mfa_token) {
        setMfaToken(data.mfa_token);
        return { requiresMfa: true };
      }
      if (!data.access_token || !data.user) throw new Error('Invalid login response');
      setAccessToken(data.access_token);
      setUser(data.user);
      return { requiresMfa: false };
    },
    async verifyMfa(code) {
      if (!mfaToken) throw new Error('MFA challenge is missing');
      const data = await postApi<AuthResponse, { code: string; mfa_token: string }>(
        '/api/v1/auth/mfa/verify',
        { code, mfa_token: mfaToken },
      );
      if (!data.access_token || !data.user) throw new Error('Invalid MFA response');
      setAccessToken(data.access_token);
      setUser(data.user);
      setMfaToken(null);
    },
    async register(registerData) {
      const data = await postApi<AuthResponse, RegisterData>(
        '/api/v1/auth/register',
        registerData,
      );
      if (!data.access_token || !data.user) throw new Error('Invalid registration response');
      setAccessToken(data.access_token);
      setUser(data.user);
    },
    async logout() {
      try {
        await postApi<{ message: string }, Record<string, never>>('/api/v1/auth/logout', {});
      } finally {
        setAccessToken(null);
        setUser(null);
        setMfaToken(null);
      }
    },
  }), [isLoading, mfaToken, user]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth must be used inside AuthProvider');
  return context;
}
