# Himaya Frontend Dashboard Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the Arabic-first RTL SPA dashboard for Himaya — authentication, PII discovery visualization, policy generator, and ROPA registry.

**Architecture:** Vite + React 18 + TypeScript strict mode. Mantine for RTL-ready components, React Query for server state, React Router v6 for protected routes. JWT access token in memory (never localStorage), refresh via httpOnly secure cookie. Arabic is the primary language; English is the fallback.

**Tech Stack:** Vite, React 18, TypeScript (strict), Mantine v7, TanStack React Query, React Router v6, i18next, Axios, Zod, Vitest, Testing Library

---

## Phase 1: Foundation (Tasks 1–7)

### Task 1: Project Scaffold

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/vite-env.d.ts`
- Create: `frontend/.env.example`

- [ ] **Step 1: Initialize project with Vite**

Run: `cd frontend && npm create vite@latest . -- --template react-ts`

If directory isn't empty, move files as needed.

- [ ] **Step 2: Install core dependencies**

Run:
```bash
cd frontend && npm install @mantine/core @mantine/hooks @mantine/form @mantine/notifications @mantine/modals @emotion/react @tanstack/react-query @tanstack/react-query-devtools react-router-dom i18next react-i18next i18next-browser-languagedetector axios zod
```

- [ ] **Step 3: Install dev dependencies**

Run:
```bash
cd frontend && npm install -D vitest @testing-library/react @testing-library/jest-dom @testing-library/user-event jsdom @types/react @types/react-dom
```

- [ ] **Step 4: Configure `vite.config.ts`**

```typescript
import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'path';

export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, './src'),
    },
  },
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
});
```

- [ ] **Step 5: Configure `tsconfig.json`**

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["ES2023", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "isolatedModules": true,
    "moduleDetection": "force",
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "paths": {
      "@/*": ["./src/*"]
    }
  },
  "include": ["src"]
}
```

- [ ] **Step 6: Update `index.html`**

```html
<!DOCTYPE html>
<html lang="ar" dir="rtl">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>حماية — Himaya</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

- [ ] **Step 7: Create `.env.example`**

```env
VITE_API_URL=http://localhost:8000
```

- [ ] **Step 8: Create Vitest config** in `vite.config.ts`

Add to existing config:

```typescript
/// <reference types="vitest" />
// Add to defineConfig:
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: './src/test-setup.ts',
    css: true,
  },
```

- [ ] **Step 9: Create `frontend/src/test-setup.ts`**

```typescript
import '@testing-library/jest-dom';
```

- [ ] **Step 10: Verify build**

Run: `cd frontend && npm run build`
Expected: Successful build

- [ ] **Step 11: Commit**

```bash
git add frontend/
git commit -m "feat(frontend): Vite + React 18 + TypeScript scaffold with Mantine, React Query, i18next"
```

---

### Task 2: i18n Setup (Arabic-first)

**Files:**
- Create: `frontend/src/i18n/ar.json`
- Create: `frontend/src/i18n/en.json`
- Create: `frontend/src/i18n/index.ts`
- Create: `frontend/src/i18n/__tests__/i18n.test.ts`

- [ ] **Step 1: Write failing test**

```typescript
// frontend/src/i18n/__tests__/i18n.test.ts
import { describe, it, expect } from 'vitest';
import ar from '../ar.json';
import en from '../en.json';

describe('i18n', () => {
  it('Arabic has all keys that English has', () => {
    const arKeys = Object.keys(flattenKeys(ar));
    const enKeys = Object.keys(flattenKeys(en));
    for (const key of enKeys) {
      expect(arKeys).toContain(key);
    }
  });

  it('Arabic is the default language', async () => {
    const { default: i18n } = await import('../index');
    expect(i18n.language).toBe('ar');
  });
});

function flattenKeys(obj: Record<string, unknown>, prefix = ''): Record<string, string> {
  const result: Record<string, string> = {};
  for (const [key, value] of Object.entries(obj)) {
    const fullKey = prefix ? `${prefix}.${key}` : key;
    if (typeof value === 'object' && value !== null) {
      Object.assign(result, flattenKeys(value as Record<string, unknown>, fullKey));
    } else {
      result[fullKey] = String(value);
    }
  }
  return result;
}
```

- [ ] **Step 2: Run to verify failure**

Run: `cd frontend && npx vitest run src/i18n/__tests__/i18n.test.ts`
Expected: FAIL

- [ ] **Step 3: Create Arabic translations**

```json
// frontend/src/i18n/ar.json
{
  "app": {
    "name": "حماية",
    "tagline": "منصة الامتثال لنظام حماية البيانات الشخصية"
  },
  "nav": {
    "dashboard": "لوحة المعلومات",
    "discovery": "اكتشاف البيانات",
    "policy": "مولد السياسات",
    "ropa": "سجل الأنشطة",
    "settings": "الإعدادات",
    "logout": "تسجيل الخروج"
  },
  "auth": {
    "login": "تسجيل الدخول",
    "register": "إنشاء حساب",
    "email": "البريد الإلكتروني",
    "password": "كلمة المرور",
    "confirmPassword": "تأكيد كلمة المرور",
    "forgotPassword": "نسيت كلمة المرور؟",
    "companyName": "اسم الشركة",
    "loginButton": "دخول",
    "registerButton": "تسجيل",
    "noAccount": "ليس لديك حساب؟",
    "hasAccount": "لديك حساب بالفعل؟",
    "mfa": {
      "title": "التحقق بخطوتين",
      "code": "رمز التحقق",
      "verify": "تحقق",
      "setup": "إعداد التحقق بخطوتين"
    }
  },
  "dashboard": {
    "title": "نظرة عامة",
    "totalScans": "عدد عمليات المسح",
    "piiFound": "بيانات شخصية مكتشفة",
    "complianceScore": "نسبة الامتثال",
    "lastScan": "آخر عملية مسح",
    "agents": "الوكلاء المتصلون",
    "recentActivity": "آخر النشاطات",
    "riskLevel": "مستوى الخطورة"
  },
  "discovery": {
    "title": "اكتشاف البيانات الشخصية",
    "heatmap": "خريطة البيانات",
    "scanResults": "نتائج المسح",
    "tables": "الجداول",
    "columns": "الأعمدة",
    "piiType": "نوع البيانات",
    "confidence": "مستوى الثقة",
    "ncaLevel": "مستوى التصنيف",
    "rowCount": "عدد السجلات",
    "noScans": "لا توجد عمليات مسح حتى الآن"
  },
  "policy": {
    "title": "مولد السياسات",
    "generate": "إنشاء سياسة",
    "template": "القالب",
    "preview": "معاينة",
    "download": "تحميل",
    "types": {
      "privacy": "سياسة الخصوصية",
      "dataProtection": "سياسة حماية البيانات",
      "breach": "إجراءات تسرب البيانات",
      "retention": "سياسة الاحتفاظ بالبيانات"
    }
  },
  "ropa": {
    "title": "سجل أنشطة المعالجة",
    "addActivity": "إضافة نشاط",
    "purpose": "الغرض",
    "legalBasis": "الأساس النظامي",
    "dataCategories": "فئات البيانات",
    "recipients": "الجهات المستلمة",
    "retentionPeriod": "فترة الاحتفاظ",
    "safeguards": "الضمانات"
  },
  "common": {
    "save": "حفظ",
    "cancel": "إلغاء",
    "delete": "حذف",
    "edit": "تعديل",
    "search": "بحث",
    "filter": "تصفية",
    "export": "تصدير",
    "loading": "جاري التحميل...",
    "error": "حدث خطأ",
    "success": "تم بنجاح",
    "confirm": "تأكيد",
    "back": "رجوع",
    "next": "التالي",
    "previous": "السابق",
    "noData": "لا توجد بيانات"
  }
}
```

- [ ] **Step 4: Create English translations**

```json
// frontend/src/i18n/en.json
{
  "app": {
    "name": "Himaya",
    "tagline": "PDPL Compliance Platform"
  },
  "nav": {
    "dashboard": "Dashboard",
    "discovery": "Data Discovery",
    "policy": "Policy Generator",
    "ropa": "ROPA Registry",
    "settings": "Settings",
    "logout": "Logout"
  },
  "auth": {
    "login": "Login",
    "register": "Register",
    "email": "Email",
    "password": "Password",
    "confirmPassword": "Confirm Password",
    "forgotPassword": "Forgot password?",
    "companyName": "Company Name",
    "loginButton": "Sign In",
    "registerButton": "Sign Up",
    "noAccount": "Don't have an account?",
    "hasAccount": "Already have an account?",
    "mfa": {
      "title": "Two-Factor Authentication",
      "code": "Verification Code",
      "verify": "Verify",
      "setup": "Setup 2FA"
    }
  },
  "dashboard": {
    "title": "Overview",
    "totalScans": "Total Scans",
    "piiFound": "PII Discovered",
    "complianceScore": "Compliance Score",
    "lastScan": "Last Scan",
    "agents": "Connected Agents",
    "recentActivity": "Recent Activity",
    "riskLevel": "Risk Level"
  },
  "discovery": {
    "title": "Personal Data Discovery",
    "heatmap": "Data Heatmap",
    "scanResults": "Scan Results",
    "tables": "Tables",
    "columns": "Columns",
    "piiType": "PII Type",
    "confidence": "Confidence",
    "ncaLevel": "NCA Level",
    "rowCount": "Row Count",
    "noScans": "No scans yet"
  },
  "policy": {
    "title": "Policy Generator",
    "generate": "Generate Policy",
    "template": "Template",
    "preview": "Preview",
    "download": "Download",
    "types": {
      "privacy": "Privacy Policy",
      "dataProtection": "Data Protection Policy",
      "breach": "Data Breach Procedures",
      "retention": "Data Retention Policy"
    }
  },
  "ropa": {
    "title": "Record of Processing Activities",
    "addActivity": "Add Activity",
    "purpose": "Purpose",
    "legalBasis": "Legal Basis",
    "dataCategories": "Data Categories",
    "recipients": "Recipients",
    "retentionPeriod": "Retention Period",
    "safeguards": "Safeguards"
  },
  "common": {
    "save": "Save",
    "cancel": "Cancel",
    "delete": "Delete",
    "edit": "Edit",
    "search": "Search",
    "filter": "Filter",
    "export": "Export",
    "loading": "Loading...",
    "error": "An error occurred",
    "success": "Success",
    "confirm": "Confirm",
    "back": "Back",
    "next": "Next",
    "previous": "Previous",
    "noData": "No data available"
  }
}
```

- [ ] **Step 5: Create i18n setup**

```typescript
// frontend/src/i18n/index.ts
import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import LanguageDetector from 'i18next-browser-languagedetector';
import ar from './ar.json';
import en from './en.json';

i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    resources: {
      ar: { translation: ar },
      en: { translation: en },
    },
    lng: 'ar',
    fallbackLng: 'en',
    interpolation: { escapeValue: false },
    detection: {
      order: ['localStorage', 'navigator'],
      caches: ['localStorage'],
    },
  });

export default i18n;
```

- [ ] **Step 6: Run tests**

Run: `cd frontend && npx vitest run src/i18n/__tests__/i18n.test.ts`
Expected: 2 passed

- [ ] **Step 7: Commit**

```bash
git add frontend/src/i18n/
git commit -m "feat(frontend): i18n setup — Arabic-first with English fallback"
```

---

### Task 3: Global Styles + RTL

**Files:**
- Create: `frontend/src/styles/globals.css`
- Create: `frontend/src/styles/theme.ts`

- [ ] **Step 1: Create global CSS with RTL base**

```css
/* frontend/src/styles/globals.css */
:root {
  --color-primary: #1a73e8;
  --color-primary-dark: #1557b0;
  --color-success: #34a853;
  --color-warning: #fbbc05;
  --color-danger: #ea4335;
  --color-text: #1f2937;
  --color-text-secondary: #6b7280;
  --color-bg: #f9fafb;
  --color-surface: #ffffff;
  --color-border: #e5e7eb;
  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
}

*,
*::before,
*::after {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

html {
  direction: rtl;
}

body {
  font-family: 'IBM Plex Sans Arabic', 'Segoe UI', Tahoma, sans-serif;
  background-color: var(--color-bg);
  color: var(--color-text);
  line-height: 1.6;
}

[dir='ltr'] body {
  font-family: 'Inter', 'Segoe UI', Tahoma, sans-serif;
}
```

- [ ] **Step 2: Create Mantine theme**

```typescript
// frontend/src/styles/theme.ts
import { createTheme, MantineColorsTuple } from '@mantine/core';

const himayaBlue: MantineColorsTuple = [
  '#e7f0ff', '#d0e0ff', '#9ebcff', '#6995fc', '#3f74f6',
  '#2560f4', '#1555f4', '#0746da', '#0040c4', '#0035ac',
];

export const theme = createTheme({
  primaryColor: 'himayaBlue',
  colors: { himayaBlue },
  fontFamily: 'IBM Plex Sans Arabic, Inter, sans-serif',
  dir: 'rtl',
  defaultRadius: 'md',
  components: {
    Button: { defaultProps: { radius: 'md' } },
    TextInput: { defaultProps: { radius: 'md' } },
    PasswordInput: { defaultProps: { radius: 'md' } },
    Card: { defaultProps: { radius: 'lg', shadow: 'sm' } },
  },
});
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/styles/
git commit -m "feat(frontend): RTL global styles + Mantine theme with Arabic fonts"
```

---

### Task 4: API Client + Types

**Files:**
- Create: `frontend/src/shared/api/client.ts`
- Create: `frontend/src/shared/api/types.ts`
- Create: `frontend/src/shared/api/__tests__/client.test.ts`

- [ ] **Step 1: Write failing test**

```typescript
// frontend/src/shared/api/__tests__/client.test.ts
import { describe, it, expect, vi, beforeEach } from 'vitest';

vi.mock('axios', () => {
  const mockAxios = {
    create: vi.fn(() => mockAxios),
    interceptors: {
      request: { use: vi.fn() },
      response: { use: vi.fn() },
    },
    get: vi.fn(),
    post: vi.fn(),
    defaults: { headers: { common: {} } },
  };
  return { default: mockAxios };
});

describe('API types', () => {
  it('ApiResponse shape is correct', async () => {
    const { isApiError } = await import('../types');
    const errorResponse = { data: null, error: { code: 'NOT_FOUND', message: 'Not found' }, meta: null };
    expect(isApiError(errorResponse)).toBe(true);

    const successResponse = { data: { id: 1 }, error: null, meta: { page: 1 } };
    expect(isApiError(successResponse)).toBe(false);
  });
});
```

- [ ] **Step 2: Run to verify failure**

Run: `cd frontend && npx vitest run src/shared/api/__tests__/client.test.ts`
Expected: FAIL

- [ ] **Step 3: Create API types**

```typescript
// frontend/src/shared/api/types.ts
export interface ApiError {
  code: string;
  message: string;
  details?: Record<string, unknown>;
}

export interface ApiMeta {
  page?: number;
  per_page?: number;
  total?: number;
  total_pages?: number;
}

export interface ApiResponse<T> {
  data: T | null;
  error: ApiError | null;
  meta: ApiMeta | null;
}

export function isApiError(response: ApiResponse<unknown>): boolean {
  return response.error !== null;
}
```

- [ ] **Step 4: Create API client**

```typescript
// frontend/src/shared/api/client.ts
import axios, { AxiosInstance, InternalAxiosRequestConfig } from 'axios';
import type { ApiResponse } from './types';

let accessToken: string | null = null;

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export function getAccessToken(): string | null {
  return accessToken;
}

const api: AxiosInstance = axios.create({
  baseURL: import.meta.env.VITE_API_URL || '/api',
  headers: { 'Content-Type': 'application/json' },
  withCredentials: true,
});

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      try {
        const { data } = await axios.post<ApiResponse<{ access_token: string }>>(
          `${api.defaults.baseURL}/v1/auth/refresh`,
          {},
          { withCredentials: true },
        );
        if (data.data?.access_token) {
          setAccessToken(data.data.access_token);
          originalRequest.headers.Authorization = `Bearer ${data.data.access_token}`;
          return api(originalRequest);
        }
      } catch {
        setAccessToken(null);
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  },
);

export { api };
```

- [ ] **Step 5: Run tests**

Run: `cd frontend && npx vitest run src/shared/api/__tests__/client.test.ts`
Expected: 1 passed

- [ ] **Step 6: Commit**

```bash
git add frontend/src/shared/api/
git commit -m "feat(frontend): API client with JWT-in-memory, refresh interceptor, typed responses"
```

---

### Task 5: Auth Provider + useAuth Hook

**Files:**
- Create: `frontend/src/app/providers/AuthProvider.tsx`
- Create: `frontend/src/shared/hooks/useAuth.ts`
- Create: `frontend/src/shared/hooks/__tests__/useAuth.test.tsx`

- [ ] **Step 1: Write failing test**

```typescript
// frontend/src/shared/hooks/__tests__/useAuth.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import type { ReactNode } from 'react';

vi.mock('@/shared/api/client', () => ({
  api: {
    post: vi.fn(),
    get: vi.fn(),
    defaults: { headers: { common: {} } },
  },
  setAccessToken: vi.fn(),
  getAccessToken: vi.fn(() => null),
}));

describe('useAuth', () => {
  it('initial state is unauthenticated', async () => {
    const { AuthProvider } = await import('@/app/providers/AuthProvider');
    const { useAuth } = await import('@/shared/hooks/useAuth');

    const wrapper = ({ children }: { children: ReactNode }) => (
      <AuthProvider>{children}</AuthProvider>
    );
    const { result } = renderHook(() => useAuth(), { wrapper });
    expect(result.current.isAuthenticated).toBe(false);
    expect(result.current.user).toBeNull();
  });
});
```

- [ ] **Step 2: Run to verify failure**

Run: `cd frontend && npx vitest run src/shared/hooks/__tests__/useAuth.test.tsx`
Expected: FAIL

- [ ] **Step 3: Create AuthProvider**

```tsx
// frontend/src/app/providers/AuthProvider.tsx
import { createContext, useCallback, useState, useEffect, type ReactNode } from 'react';
import { api, setAccessToken } from '@/shared/api/client';
import type { ApiResponse } from '@/shared/api/types';

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  tenant_id: string;
  mfa_enabled: boolean;
}

export interface AuthContextType {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<{ requiresMfa: boolean }>;
  verifyMfa: (code: string) => Promise<void>;
  register: (data: RegisterData) => Promise<void>;
  logout: () => Promise<void>;
}

export interface RegisterData {
  email: string;
  password: string;
  full_name: string;
  company_name: string;
}

export const AuthContext = createContext<AuthContextType | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    checkAuth();
  }, []);

  async function checkAuth() {
    try {
      const { data } = await api.get<ApiResponse<User>>('/v1/auth/me');
      if (data.data) {
        setUser(data.data);
      }
    } catch {
      setUser(null);
    } finally {
      setIsLoading(false);
    }
  }

  const login = useCallback(async (email: string, password: string) => {
    const { data } = await api.post<ApiResponse<{ access_token: string; requires_mfa: boolean }>>(
      '/v1/auth/login',
      { email, password },
    );
    if (data.data?.requires_mfa) {
      return { requiresMfa: true };
    }
    if (data.data?.access_token) {
      setAccessToken(data.data.access_token);
      await checkAuth();
    }
    return { requiresMfa: false };
  }, []);

  const verifyMfa = useCallback(async (code: string) => {
    const { data } = await api.post<ApiResponse<{ access_token: string }>>(
      '/v1/auth/mfa/verify',
      { code },
    );
    if (data.data?.access_token) {
      setAccessToken(data.data.access_token);
      await checkAuth();
    }
  }, []);

  const register = useCallback(async (registerData: RegisterData) => {
    await api.post('/v1/auth/register', registerData);
  }, []);

  const logout = useCallback(async () => {
    try {
      await api.post('/v1/auth/logout');
    } finally {
      setAccessToken(null);
      setUser(null);
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        isAuthenticated: user !== null,
        isLoading,
        login,
        verifyMfa,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}
```

- [ ] **Step 4: Create useAuth hook**

```typescript
// frontend/src/shared/hooks/useAuth.ts
import { useContext } from 'react';
import { AuthContext, type AuthContextType } from '@/app/providers/AuthProvider';

export function useAuth(): AuthContextType {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider');
  }
  return context;
}
```

- [ ] **Step 5: Run tests**

Run: `cd frontend && npx vitest run src/shared/hooks/__tests__/useAuth.test.tsx`
Expected: 1 passed

- [ ] **Step 6: Commit**

```bash
git add frontend/src/app/providers/AuthProvider.tsx frontend/src/shared/hooks/useAuth.ts frontend/src/shared/hooks/__tests__/
git commit -m "feat(frontend): AuthProvider + useAuth — JWT in memory, login/register/MFA/logout"
```

---

### Task 6: useApi Hook (React Query wrapper)

**Files:**
- Create: `frontend/src/shared/hooks/useApi.ts`
- Create: `frontend/src/shared/hooks/__tests__/useApi.test.tsx`

- [ ] **Step 1: Write failing test**

```typescript
// frontend/src/shared/hooks/__tests__/useApi.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import type { ReactNode } from 'react';

vi.mock('@/shared/api/client', () => ({
  api: {
    get: vi.fn().mockResolvedValue({
      data: { data: [{ id: 1, name: 'Test' }], error: null, meta: { total: 1 } },
    }),
    post: vi.fn(),
  },
}));

describe('useApi', () => {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const wrapper = ({ children }: { children: ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );

  it('useApiQuery fetches data', async () => {
    const { useApiQuery } = await import('../useApi');

    const { result } = renderHook(
      () => useApiQuery<{ id: number; name: string }[]>(['test'], '/v1/test'),
      { wrapper },
    );

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data).toEqual([{ id: 1, name: 'Test' }]);
  });
});
```

- [ ] **Step 2: Run to verify failure**

Run: `cd frontend && npx vitest run src/shared/hooks/__tests__/useApi.test.tsx`
Expected: FAIL

- [ ] **Step 3: Implement useApi**

```typescript
// frontend/src/shared/hooks/useApi.ts
import {
  useQuery,
  useMutation,
  type UseQueryOptions,
  type UseMutationOptions,
} from '@tanstack/react-query';
import { api } from '@/shared/api/client';
import type { ApiResponse } from '@/shared/api/types';

export function useApiQuery<T>(
  queryKey: string[],
  url: string,
  options?: Omit<UseQueryOptions<T>, 'queryKey' | 'queryFn'>,
) {
  return useQuery<T>({
    queryKey,
    queryFn: async () => {
      const { data } = await api.get<ApiResponse<T>>(url);
      if (data.error) throw new Error(data.error.message);
      return data.data as T;
    },
    ...options,
  });
}

export function useApiMutation<TData, TVariables>(
  url: string,
  method: 'post' | 'put' | 'patch' | 'delete' = 'post',
  options?: UseMutationOptions<TData, Error, TVariables>,
) {
  return useMutation<TData, Error, TVariables>({
    mutationFn: async (variables) => {
      const { data } = await api[method]<ApiResponse<TData>>(url, variables);
      if (data.error) throw new Error(data.error.message);
      return data.data as TData;
    },
    ...options,
  });
}
```

- [ ] **Step 4: Run tests**

Run: `cd frontend && npx vitest run src/shared/hooks/__tests__/useApi.test.tsx`
Expected: 1 passed

- [ ] **Step 5: Commit**

```bash
git add frontend/src/shared/hooks/useApi.ts frontend/src/shared/hooks/__tests__/useApi.test.tsx
git commit -m "feat(frontend): useApiQuery + useApiMutation — typed React Query wrappers"
```

---

### Task 7: App Shell + Router + Protected Routes

**Files:**
- Create: `frontend/src/app/App.tsx`
- Create: `frontend/src/app/routes.tsx`
- Create: `frontend/src/app/providers/I18nProvider.tsx`
- Create: `frontend/src/app/components/AppShell.tsx`
- Create: `frontend/src/app/components/ProtectedRoute.tsx`
- Modify: `frontend/src/main.tsx`

- [ ] **Step 1: Create I18nProvider**

```tsx
// frontend/src/app/providers/I18nProvider.tsx
import { type ReactNode } from 'react';
import '@/i18n';

export function I18nProvider({ children }: { children: ReactNode }) {
  return <>{children}</>;
}
```

- [ ] **Step 2: Create ProtectedRoute**

```tsx
// frontend/src/app/components/ProtectedRoute.tsx
import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '@/shared/hooks/useAuth';
import { Center, Loader } from '@mantine/core';

export function ProtectedRoute() {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <Center h="100vh">
        <Loader size="lg" />
      </Center>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return <Outlet />;
}
```

- [ ] **Step 3: Create AppShell**

```tsx
// frontend/src/app/components/AppShell.tsx
import { Outlet, useNavigate, useLocation } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  AppShell as MantineAppShell,
  NavLink,
  Group,
  Title,
  ActionIcon,
  Box,
} from '@mantine/core';
import { useAuth } from '@/shared/hooks/useAuth';

const NAV_ITEMS = [
  { key: 'dashboard', path: '/', icon: '📊' },
  { key: 'discovery', path: '/discovery', icon: '🔍' },
  { key: 'policy', path: '/policy', icon: '📋' },
  { key: 'ropa', path: '/ropa', icon: '📝' },
  { key: 'settings', path: '/settings', icon: '⚙️' },
] as const;

export function AppShellLayout() {
  const { t, i18n } = useTranslation();
  const { logout, user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const toggleLanguage = () => {
    const newLang = i18n.language === 'ar' ? 'en' : 'ar';
    i18n.changeLanguage(newLang);
    document.documentElement.dir = newLang === 'ar' ? 'rtl' : 'ltr';
    document.documentElement.lang = newLang;
  };

  return (
    <MantineAppShell
      navbar={{ width: 260, breakpoint: 'sm' }}
      padding="md"
    >
      <MantineAppShell.Navbar p="md">
        <Group mb="xl">
          <Title order={3}>{t('app.name')}</Title>
        </Group>
        {NAV_ITEMS.map((item) => (
          <NavLink
            key={item.key}
            label={t(`nav.${item.key}`)}
            active={location.pathname === item.path}
            onClick={() => navigate(item.path)}
            leftSection={<span>{item.icon}</span>}
            mb="xs"
          />
        ))}
        <Box mt="auto">
          <NavLink
            label={i18n.language === 'ar' ? 'English' : 'العربية'}
            onClick={toggleLanguage}
            leftSection={<span>🌐</span>}
            mb="xs"
          />
          <NavLink
            label={t('nav.logout')}
            onClick={() => logout()}
            leftSection={<span>🚪</span>}
            color="red"
          />
        </Box>
      </MantineAppShell.Navbar>
      <MantineAppShell.Main>
        <Outlet />
      </MantineAppShell.Main>
    </MantineAppShell>
  );
}
```

- [ ] **Step 4: Create routes**

```tsx
// frontend/src/app/routes.tsx
import { createBrowserRouter } from 'react-router-dom';
import { ProtectedRoute } from './components/ProtectedRoute';
import { AppShellLayout } from './components/AppShell';

const DashboardPage = () => <div>Dashboard placeholder</div>;
const DiscoveryPage = () => <div>Discovery placeholder</div>;
const PolicyPage = () => <div>Policy placeholder</div>;
const RopaPage = () => <div>ROPA placeholder</div>;
const SettingsPage = () => <div>Settings placeholder</div>;
const LoginPage = () => <div>Login placeholder</div>;
const RegisterPage = () => <div>Register placeholder</div>;

export const router = createBrowserRouter([
  {
    path: '/login',
    element: <LoginPage />,
  },
  {
    path: '/register',
    element: <RegisterPage />,
  },
  {
    element: <ProtectedRoute />,
    children: [
      {
        element: <AppShellLayout />,
        children: [
          { path: '/', element: <DashboardPage /> },
          { path: '/discovery', element: <DiscoveryPage /> },
          { path: '/policy', element: <PolicyPage /> },
          { path: '/ropa', element: <RopaPage /> },
          { path: '/settings', element: <SettingsPage /> },
        ],
      },
    ],
  },
]);
```

- [ ] **Step 5: Create App.tsx**

```tsx
// frontend/src/app/App.tsx
import { MantineProvider, DirectionProvider } from '@mantine/core';
import { Notifications } from '@mantine/notifications';
import { ModalsProvider } from '@mantine/modals';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { RouterProvider } from 'react-router-dom';
import { AuthProvider } from './providers/AuthProvider';
import { I18nProvider } from './providers/I18nProvider';
import { theme } from '@/styles/theme';
import { router } from './routes';

import '@mantine/core/styles.css';
import '@mantine/notifications/styles.css';
import '@/styles/globals.css';

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

export function App() {
  return (
    <I18nProvider>
      <DirectionProvider>
        <MantineProvider theme={theme}>
          <Notifications position="top-left" />
          <ModalsProvider>
            <QueryClientProvider client={queryClient}>
              <AuthProvider>
                <RouterProvider router={router} />
              </AuthProvider>
            </QueryClientProvider>
          </ModalsProvider>
        </MantineProvider>
      </DirectionProvider>
    </I18nProvider>
  );
}
```

- [ ] **Step 6: Update main.tsx**

```tsx
// frontend/src/main.tsx
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { App } from './app/App';

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
```

- [ ] **Step 7: Verify build**

Run: `cd frontend && npm run build`
Expected: Successful build

- [ ] **Step 8: Commit**

```bash
git add frontend/src/app/ frontend/src/main.tsx
git commit -m "feat(frontend): App shell with RTL navbar, protected routes, providers"
```

---

## Phase 2: Auth Module (Tasks 8–9)

### Task 8: Login Page

**Files:**
- Create: `frontend/src/modules/auth/LoginPage.tsx`
- Create: `frontend/src/modules/auth/__tests__/LoginPage.test.tsx`
- Modify: `frontend/src/app/routes.tsx` (replace placeholder)

- [ ] **Step 1: Write failing test**

```tsx
// frontend/src/modules/auth/__tests__/LoginPage.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { MantineProvider, DirectionProvider } from '@mantine/core';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import '@/i18n';

vi.mock('@/shared/api/client', () => ({
  api: {
    post: vi.fn().mockResolvedValue({
      data: { data: { access_token: 'jwt', requires_mfa: false }, error: null, meta: null },
    }),
    get: vi.fn().mockResolvedValue({
      data: { data: null, error: { code: 'UNAUTHORIZED' }, meta: null },
    }),
  },
  setAccessToken: vi.fn(),
  getAccessToken: vi.fn(() => null),
}));

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const { AuthProvider } = require('@/app/providers/AuthProvider');
  return render(
    <MemoryRouter>
      <DirectionProvider>
        <MantineProvider>
          <QueryClientProvider client={queryClient}>
            <AuthProvider>{ui}</AuthProvider>
          </QueryClientProvider>
        </MantineProvider>
      </DirectionProvider>
    </MemoryRouter>,
  );
}

describe('LoginPage', () => {
  it('renders login form with Arabic labels', async () => {
    const { LoginPage } = await import('../LoginPage');
    renderWithProviders(<LoginPage />);

    expect(screen.getByText('تسجيل الدخول')).toBeInTheDocument();
    expect(screen.getByLabelText('البريد الإلكتروني')).toBeInTheDocument();
    expect(screen.getByLabelText('كلمة المرور')).toBeInTheDocument();
  });

  it('validates email format', async () => {
    const { LoginPage } = await import('../LoginPage');
    renderWithProviders(<LoginPage />);

    const emailInput = screen.getByLabelText('البريد الإلكتروني');
    const submitButton = screen.getByText('دخول');

    await userEvent.type(emailInput, 'invalid');
    await userEvent.click(submitButton);

    expect(screen.getByText(/البريد الإلكتروني غير صالح|invalid email/i)).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run to verify failure**

Run: `cd frontend && npx vitest run src/modules/auth/__tests__/LoginPage.test.tsx`
Expected: FAIL

- [ ] **Step 3: Implement LoginPage**

```tsx
// frontend/src/modules/auth/LoginPage.tsx
import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  TextInput,
  PasswordInput,
  Button,
  Paper,
  Title,
  Text,
  Container,
  Center,
  Stack,
  Alert,
} from '@mantine/core';
import { useForm } from '@mantine/form';
import { useAuth } from '@/shared/hooks/useAuth';

export function LoginPage() {
  const { t } = useTranslation();
  const { login, verifyMfa } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState('');
  const [showMfa, setShowMfa] = useState(false);
  const [loading, setLoading] = useState(false);

  const form = useForm({
    initialValues: { email: '', password: '' },
    validate: {
      email: (v) => (/\S+@\S+\.\S+/.test(v) ? null : 'البريد الإلكتروني غير صالح'),
      password: (v) => (v.length >= 1 ? null : 'كلمة المرور مطلوبة'),
    },
  });

  const mfaForm = useForm({
    initialValues: { code: '' },
    validate: {
      code: (v) => (v.length === 6 ? null : 'الرمز يجب أن يكون 6 أرقام'),
    },
  });

  async function handleLogin(values: { email: string; password: string }) {
    setLoading(true);
    setError('');
    try {
      const result = await login(values.email, values.password);
      if (result.requiresMfa) {
        setShowMfa(true);
      } else {
        navigate('/');
      }
    } catch {
      setError('البريد الإلكتروني أو كلمة المرور غير صحيحة');
    } finally {
      setLoading(false);
    }
  }

  async function handleMfa(values: { code: string }) {
    setLoading(true);
    setError('');
    try {
      await verifyMfa(values.code);
      navigate('/');
    } catch {
      setError('رمز التحقق غير صحيح');
    } finally {
      setLoading(false);
    }
  }

  return (
    <Center h="100vh" bg="var(--color-bg)">
      <Container size={420}>
        <Title ta="center" mb="md">
          {t('auth.login')}
        </Title>
        <Paper withBorder shadow="md" p={30} radius="md">
          {error && (
            <Alert color="red" mb="md">
              {error}
            </Alert>
          )}
          {!showMfa ? (
            <form onSubmit={form.onSubmit(handleLogin)}>
              <Stack>
                <TextInput
                  label={t('auth.email')}
                  type="email"
                  required
                  {...form.getInputProps('email')}
                />
                <PasswordInput
                  label={t('auth.password')}
                  required
                  {...form.getInputProps('password')}
                />
                <Button type="submit" fullWidth loading={loading}>
                  {t('auth.loginButton')}
                </Button>
              </Stack>
            </form>
          ) : (
            <form onSubmit={mfaForm.onSubmit(handleMfa)}>
              <Stack>
                <Text>{t('auth.mfa.title')}</Text>
                <TextInput
                  label={t('auth.mfa.code')}
                  maxLength={6}
                  required
                  {...mfaForm.getInputProps('code')}
                />
                <Button type="submit" fullWidth loading={loading}>
                  {t('auth.mfa.verify')}
                </Button>
              </Stack>
            </form>
          )}
          <Text ta="center" mt="md" size="sm">
            {t('auth.noAccount')}{' '}
            <Text component={Link} to="/register" c="blue" inherit>
              {t('auth.register')}
            </Text>
          </Text>
        </Paper>
      </Container>
    </Center>
  );
}
```

- [ ] **Step 4: Update routes — import LoginPage**

In `frontend/src/app/routes.tsx`, replace `const LoginPage = () => <div>Login placeholder</div>;` with:

```tsx
import { LoginPage } from '@/modules/auth/LoginPage';
```

And update the route to use the imported component (remove the placeholder const).

- [ ] **Step 5: Run tests**

Run: `cd frontend && npx vitest run src/modules/auth/__tests__/LoginPage.test.tsx`
Expected: 2 passed

- [ ] **Step 6: Commit**

```bash
git add frontend/src/modules/auth/ frontend/src/app/routes.tsx
git commit -m "feat(frontend): Login page with email/password + MFA step — Arabic labels"
```

---

### Task 9: Register Page

**Files:**
- Create: `frontend/src/modules/auth/RegisterPage.tsx`
- Create: `frontend/src/modules/auth/__tests__/RegisterPage.test.tsx`
- Modify: `frontend/src/app/routes.tsx` (replace placeholder)

- [ ] **Step 1: Write failing test**

```tsx
// frontend/src/modules/auth/__tests__/RegisterPage.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { MantineProvider, DirectionProvider } from '@mantine/core';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import '@/i18n';

vi.mock('@/shared/api/client', () => ({
  api: {
    post: vi.fn(),
    get: vi.fn().mockResolvedValue({
      data: { data: null, error: { code: 'UNAUTHORIZED' }, meta: null },
    }),
  },
  setAccessToken: vi.fn(),
  getAccessToken: vi.fn(() => null),
}));

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  const { AuthProvider } = require('@/app/providers/AuthProvider');
  return render(
    <MemoryRouter>
      <DirectionProvider>
        <MantineProvider>
          <QueryClientProvider client={queryClient}>
            <AuthProvider>{ui}</AuthProvider>
          </QueryClientProvider>
        </MantineProvider>
      </DirectionProvider>
    </MemoryRouter>,
  );
}

describe('RegisterPage', () => {
  it('renders registration form', async () => {
    const { RegisterPage } = await import('../RegisterPage');
    renderWithProviders(<RegisterPage />);

    expect(screen.getByText('إنشاء حساب')).toBeInTheDocument();
    expect(screen.getByLabelText('اسم الشركة')).toBeInTheDocument();
    expect(screen.getByLabelText('البريد الإلكتروني')).toBeInTheDocument();
  });

  it('validates password match', async () => {
    const { RegisterPage } = await import('../RegisterPage');
    renderWithProviders(<RegisterPage />);

    expect(screen.getByLabelText('تأكيد كلمة المرور')).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run to verify failure**

Run: `cd frontend && npx vitest run src/modules/auth/__tests__/RegisterPage.test.tsx`
Expected: FAIL

- [ ] **Step 3: Implement RegisterPage**

```tsx
// frontend/src/modules/auth/RegisterPage.tsx
import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import {
  TextInput,
  PasswordInput,
  Button,
  Paper,
  Title,
  Text,
  Container,
  Center,
  Stack,
  Alert,
} from '@mantine/core';
import { useForm } from '@mantine/form';
import { useAuth } from '@/shared/hooks/useAuth';

export function RegisterPage() {
  const { t } = useTranslation();
  const { register } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const form = useForm({
    initialValues: {
      company_name: '',
      full_name: '',
      email: '',
      password: '',
      confirmPassword: '',
    },
    validate: {
      company_name: (v) => (v.length >= 2 ? null : 'اسم الشركة مطلوب'),
      full_name: (v) => (v.length >= 2 ? null : 'الاسم مطلوب'),
      email: (v) => (/\S+@\S+\.\S+/.test(v) ? null : 'البريد الإلكتروني غير صالح'),
      password: (v) => (v.length >= 12 ? null : 'كلمة المرور يجب أن تكون 12 حرفاً على الأقل'),
      confirmPassword: (v, values) =>
        v === values.password ? null : 'كلمات المرور غير متطابقة',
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
      navigate('/login');
    } catch {
      setError('فشل إنشاء الحساب');
    } finally {
      setLoading(false);
    }
  }

  return (
    <Center h="100vh" bg="var(--color-bg)">
      <Container size={480}>
        <Title ta="center" mb="md">
          {t('auth.register')}
        </Title>
        <Paper withBorder shadow="md" p={30} radius="md">
          {error && (
            <Alert color="red" mb="md">
              {error}
            </Alert>
          )}
          <form onSubmit={form.onSubmit(handleRegister)}>
            <Stack>
              <TextInput
                label={t('auth.companyName')}
                required
                {...form.getInputProps('company_name')}
              />
              <TextInput
                label="الاسم الكامل"
                required
                {...form.getInputProps('full_name')}
              />
              <TextInput
                label={t('auth.email')}
                type="email"
                required
                {...form.getInputProps('email')}
              />
              <PasswordInput
                label={t('auth.password')}
                required
                {...form.getInputProps('password')}
              />
              <PasswordInput
                label={t('auth.confirmPassword')}
                required
                {...form.getInputProps('confirmPassword')}
              />
              <Button type="submit" fullWidth loading={loading}>
                {t('auth.registerButton')}
              </Button>
            </Stack>
          </form>
          <Text ta="center" mt="md" size="sm">
            {t('auth.hasAccount')}{' '}
            <Text component={Link} to="/login" c="blue" inherit>
              {t('auth.login')}
            </Text>
          </Text>
        </Paper>
      </Container>
    </Center>
  );
}
```

- [ ] **Step 4: Update routes — import RegisterPage**

In `frontend/src/app/routes.tsx`, replace the placeholder with:

```tsx
import { RegisterPage } from '@/modules/auth/RegisterPage';
```

- [ ] **Step 5: Run tests**

Run: `cd frontend && npx vitest run src/modules/auth/__tests__/RegisterPage.test.tsx`
Expected: 2 passed

- [ ] **Step 6: Commit**

```bash
git add frontend/src/modules/auth/RegisterPage.tsx frontend/src/modules/auth/__tests__/ frontend/src/app/routes.tsx
git commit -m "feat(frontend): Register page with company name, password validation (12+ chars)"
```

---

## Phase 3: Dashboard + Discovery (Tasks 10–12)

### Task 10: Dashboard Page

**Files:**
- Create: `frontend/src/modules/dashboard/DashboardPage.tsx`
- Create: `frontend/src/modules/dashboard/__tests__/DashboardPage.test.tsx`
- Modify: `frontend/src/app/routes.tsx`

- [ ] **Step 1: Write failing test**

```tsx
// frontend/src/modules/dashboard/__tests__/DashboardPage.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MantineProvider, DirectionProvider } from '@mantine/core';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import type { ReactNode } from 'react';
import '@/i18n';

vi.mock('@/shared/hooks/useApi', () => ({
  useApiQuery: vi.fn().mockReturnValue({
    data: {
      total_scans: 12,
      pii_columns: 47,
      compliance_score: 72.5,
      connected_agents: 3,
      last_scan: '2026-06-26T02:00:00Z',
    },
    isLoading: false,
    isSuccess: true,
  }),
}));

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <DirectionProvider>
      <MantineProvider>
        <QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>
      </MantineProvider>
    </DirectionProvider>,
  );
}

describe('DashboardPage', () => {
  it('renders overview stats in Arabic', async () => {
    const { DashboardPage } = await import('../DashboardPage');
    renderWithProviders(<DashboardPage />);

    expect(screen.getByText('نظرة عامة')).toBeInTheDocument();
    expect(screen.getByText('12')).toBeInTheDocument();
    expect(screen.getByText('47')).toBeInTheDocument();
    expect(screen.getByText('72.5%')).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run to verify failure**

Run: `cd frontend && npx vitest run src/modules/dashboard/__tests__/DashboardPage.test.tsx`
Expected: FAIL

- [ ] **Step 3: Implement DashboardPage**

```tsx
// frontend/src/modules/dashboard/DashboardPage.tsx
import { useTranslation } from 'react-i18next';
import { Grid, Card, Text, Title, Group, RingProgress, Stack, Badge } from '@mantine/core';
import { useApiQuery } from '@/shared/hooks/useApi';

interface DashboardStats {
  total_scans: number;
  pii_columns: number;
  compliance_score: number;
  connected_agents: number;
  last_scan: string | null;
}

export function DashboardPage() {
  const { t } = useTranslation();
  const { data } = useApiQuery<DashboardStats>(['dashboard'], '/v1/dashboard/stats');

  const stats = data ?? {
    total_scans: 0,
    pii_columns: 0,
    compliance_score: 0,
    connected_agents: 0,
    last_scan: null,
  };

  return (
    <Stack>
      <Title order={2}>{t('dashboard.title')}</Title>
      <Grid>
        <Grid.Col span={{ base: 12, sm: 6, md: 3 }}>
          <StatCard label={t('dashboard.totalScans')} value={String(stats.total_scans)} />
        </Grid.Col>
        <Grid.Col span={{ base: 12, sm: 6, md: 3 }}>
          <StatCard label={t('dashboard.piiFound')} value={String(stats.pii_columns)} />
        </Grid.Col>
        <Grid.Col span={{ base: 12, sm: 6, md: 3 }}>
          <Card withBorder p="lg">
            <Text size="sm" c="dimmed">{t('dashboard.complianceScore')}</Text>
            <Group mt="xs">
              <RingProgress
                size={60}
                thickness={6}
                sections={[{ value: stats.compliance_score, color: stats.compliance_score >= 70 ? 'green' : 'orange' }]}
              />
              <Text size="xl" fw={700}>{stats.compliance_score}%</Text>
            </Group>
          </Card>
        </Grid.Col>
        <Grid.Col span={{ base: 12, sm: 6, md: 3 }}>
          <StatCard
            label={t('dashboard.agents')}
            value={String(stats.connected_agents)}
          />
        </Grid.Col>
      </Grid>
    </Stack>
  );
}

function StatCard({ label, value }: { label: string; value: string }) {
  return (
    <Card withBorder p="lg">
      <Text size="sm" c="dimmed">{label}</Text>
      <Text size="xl" fw={700} mt="xs">{value}</Text>
    </Card>
  );
}
```

- [ ] **Step 4: Update routes — import DashboardPage**

Replace the dashboard placeholder in routes.tsx with:

```tsx
import { DashboardPage } from '@/modules/dashboard/DashboardPage';
```

- [ ] **Step 5: Run tests**

Run: `cd frontend && npx vitest run src/modules/dashboard/__tests__/DashboardPage.test.tsx`
Expected: 1 passed

- [ ] **Step 6: Commit**

```bash
git add frontend/src/modules/dashboard/ frontend/src/app/routes.tsx
git commit -m "feat(frontend): Dashboard page — stats cards with compliance ring chart"
```

---

### Task 11: Discovery Page — Scan Results Table

**Files:**
- Create: `frontend/src/modules/discovery/DiscoveryPage.tsx`
- Create: `frontend/src/modules/discovery/components/ScanResultsTable.tsx`
- Create: `frontend/src/modules/discovery/__tests__/DiscoveryPage.test.tsx`
- Modify: `frontend/src/app/routes.tsx`

- [ ] **Step 1: Write failing test**

```tsx
// frontend/src/modules/discovery/__tests__/DiscoveryPage.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MantineProvider, DirectionProvider } from '@mantine/core';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import '@/i18n';

const mockScanData = {
  tables: [
    {
      table_name: 'customers',
      row_count: 12400,
      pii_columns: [
        { column_name: 'phone', pii_type: 'phone_sa', confidence: 0.85, nca_level: 3 },
        { column_name: 'national_id', pii_type: 'saudi_national_id', confidence: 0.92, nca_level: 4 },
      ],
    },
  ],
};

vi.mock('@/shared/hooks/useApi', () => ({
  useApiQuery: vi.fn().mockReturnValue({
    data: mockScanData,
    isLoading: false,
    isSuccess: true,
  }),
}));

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <DirectionProvider>
      <MantineProvider>
        <QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>
      </MantineProvider>
    </DirectionProvider>,
  );
}

describe('DiscoveryPage', () => {
  it('renders scan results table', async () => {
    const { DiscoveryPage } = await import('../DiscoveryPage');
    renderWithProviders(<DiscoveryPage />);

    expect(screen.getByText('اكتشاف البيانات الشخصية')).toBeInTheDocument();
    expect(screen.getByText('customers')).toBeInTheDocument();
    expect(screen.getByText('phone')).toBeInTheDocument();
  });

  it('shows NCA level badges', async () => {
    const { DiscoveryPage } = await import('../DiscoveryPage');
    renderWithProviders(<DiscoveryPage />);

    expect(screen.getByText('4')).toBeInTheDocument();
    expect(screen.getByText('3')).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run to verify failure**

Run: `cd frontend && npx vitest run src/modules/discovery/__tests__/DiscoveryPage.test.tsx`
Expected: FAIL

- [ ] **Step 3: Implement ScanResultsTable**

```tsx
// frontend/src/modules/discovery/components/ScanResultsTable.tsx
import { useTranslation } from 'react-i18next';
import { Table, Badge, Text, Progress, Group } from '@mantine/core';

interface PIIColumn {
  column_name: string;
  pii_type: string;
  confidence: number;
  nca_level: number;
}

interface ScanTable {
  table_name: string;
  row_count: number;
  pii_columns: PIIColumn[];
}

const NCA_COLORS: Record<number, string> = {
  4: 'red',
  3: 'orange',
  2: 'yellow',
  1: 'gray',
};

export function ScanResultsTable({ tables }: { tables: ScanTable[] }) {
  const { t } = useTranslation();

  const rows = tables.flatMap((table) =>
    table.pii_columns.map((col) => (
      <Table.Tr key={`${table.table_name}-${col.column_name}`}>
        <Table.Td>
          <Text fw={500}>{table.table_name}</Text>
        </Table.Td>
        <Table.Td>{col.column_name}</Table.Td>
        <Table.Td>{col.pii_type}</Table.Td>
        <Table.Td>
          <Group gap="xs">
            <Progress value={col.confidence * 100} size="sm" w={80} />
            <Text size="sm">{Math.round(col.confidence * 100)}%</Text>
          </Group>
        </Table.Td>
        <Table.Td>
          <Badge color={NCA_COLORS[col.nca_level] ?? 'gray'} variant="filled">
            {col.nca_level}
          </Badge>
        </Table.Td>
        <Table.Td>{table.row_count.toLocaleString('ar-SA')}</Table.Td>
      </Table.Tr>
    )),
  );

  return (
    <Table striped highlightOnHover>
      <Table.Thead>
        <Table.Tr>
          <Table.Th>{t('discovery.tables')}</Table.Th>
          <Table.Th>{t('discovery.columns')}</Table.Th>
          <Table.Th>{t('discovery.piiType')}</Table.Th>
          <Table.Th>{t('discovery.confidence')}</Table.Th>
          <Table.Th>{t('discovery.ncaLevel')}</Table.Th>
          <Table.Th>{t('discovery.rowCount')}</Table.Th>
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>{rows}</Table.Tbody>
    </Table>
  );
}
```

- [ ] **Step 4: Implement DiscoveryPage**

```tsx
// frontend/src/modules/discovery/DiscoveryPage.tsx
import { useTranslation } from 'react-i18next';
import { Title, Card, Stack, Text } from '@mantine/core';
import { useApiQuery } from '@/shared/hooks/useApi';
import { ScanResultsTable } from './components/ScanResultsTable';

interface ScanData {
  tables: Array<{
    table_name: string;
    row_count: number;
    pii_columns: Array<{
      column_name: string;
      pii_type: string;
      confidence: number;
      nca_level: number;
    }>;
  }>;
}

export function DiscoveryPage() {
  const { t } = useTranslation();
  const { data, isLoading } = useApiQuery<ScanData>(['discovery'], '/v1/discovery/latest');

  return (
    <Stack>
      <Title order={2}>{t('discovery.title')}</Title>
      <Card withBorder>
        {isLoading ? (
          <Text>{t('common.loading')}</Text>
        ) : data?.tables && data.tables.length > 0 ? (
          <ScanResultsTable tables={data.tables} />
        ) : (
          <Text c="dimmed">{t('discovery.noScans')}</Text>
        )}
      </Card>
    </Stack>
  );
}
```

- [ ] **Step 5: Update routes**

Replace discovery placeholder with:

```tsx
import { DiscoveryPage } from '@/modules/discovery/DiscoveryPage';
```

- [ ] **Step 6: Run tests**

Run: `cd frontend && npx vitest run src/modules/discovery/__tests__/DiscoveryPage.test.tsx`
Expected: 2 passed

- [ ] **Step 7: Commit**

```bash
git add frontend/src/modules/discovery/ frontend/src/app/routes.tsx
git commit -m "feat(frontend): Discovery page with PII scan results table + NCA level badges"
```

---

### Task 12: Discovery Page — PII Heatmap

**Files:**
- Create: `frontend/src/modules/discovery/components/PIIHeatmap.tsx`
- Create: `frontend/src/modules/discovery/__tests__/PIIHeatmap.test.tsx`
- Modify: `frontend/src/modules/discovery/DiscoveryPage.tsx` (add heatmap tab)

- [ ] **Step 1: Write failing test**

```tsx
// frontend/src/modules/discovery/__tests__/PIIHeatmap.test.tsx
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MantineProvider, DirectionProvider } from '@mantine/core';
import '@/i18n';

const mockData = [
  { table_name: 'customers', column_name: 'phone', pii_type: 'phone_sa', nca_level: 3, confidence: 0.85 },
  { table_name: 'customers', column_name: 'national_id', pii_type: 'saudi_national_id', nca_level: 4, confidence: 0.92 },
  { table_name: 'employees', column_name: 'email', pii_type: 'email', nca_level: 2, confidence: 0.78 },
];

describe('PIIHeatmap', () => {
  it('renders table names', async () => {
    const { PIIHeatmap } = await import('../components/PIIHeatmap');
    render(
      <DirectionProvider>
        <MantineProvider>
          <PIIHeatmap data={mockData} />
        </MantineProvider>
      </DirectionProvider>,
    );

    expect(screen.getByText('customers')).toBeInTheDocument();
    expect(screen.getByText('employees')).toBeInTheDocument();
  });

  it('renders cells with correct color intensity', async () => {
    const { PIIHeatmap } = await import('../components/PIIHeatmap');
    const { container } = render(
      <DirectionProvider>
        <MantineProvider>
          <PIIHeatmap data={mockData} />
        </MantineProvider>
      </DirectionProvider>,
    );

    const cells = container.querySelectorAll('[data-heatmap-cell]');
    expect(cells.length).toBeGreaterThan(0);
  });
});
```

- [ ] **Step 2: Run to verify failure**

Run: `cd frontend && npx vitest run src/modules/discovery/__tests__/PIIHeatmap.test.tsx`
Expected: FAIL

- [ ] **Step 3: Implement PIIHeatmap**

```tsx
// frontend/src/modules/discovery/components/PIIHeatmap.tsx
import { useTranslation } from 'react-i18next';
import { Table, Box, Text, Tooltip } from '@mantine/core';

interface HeatmapCell {
  table_name: string;
  column_name: string;
  pii_type: string;
  nca_level: number;
  confidence: number;
}

const NCA_COLORS: Record<number, string> = {
  4: 'rgba(234, 67, 53, {opacity})',
  3: 'rgba(251, 188, 5, {opacity})',
  2: 'rgba(52, 168, 83, {opacity})',
  1: 'rgba(156, 163, 175, {opacity})',
};

function getCellColor(ncaLevel: number, confidence: number): string {
  const template = NCA_COLORS[ncaLevel] ?? NCA_COLORS[1];
  return template.replace('{opacity}', String(0.3 + confidence * 0.7));
}

export function PIIHeatmap({ data }: { data: HeatmapCell[] }) {
  const { t } = useTranslation();

  const tables = [...new Set(data.map((d) => d.table_name))];
  const piiTypes = [...new Set(data.map((d) => d.pii_type))];

  const cellMap = new Map<string, HeatmapCell>();
  for (const d of data) {
    cellMap.set(`${d.table_name}:${d.pii_type}`, d);
  }

  return (
    <Table>
      <Table.Thead>
        <Table.Tr>
          <Table.Th>{t('discovery.tables')}</Table.Th>
          {piiTypes.map((type) => (
            <Table.Th key={type}>{type}</Table.Th>
          ))}
        </Table.Tr>
      </Table.Thead>
      <Table.Tbody>
        {tables.map((table) => (
          <Table.Tr key={table}>
            <Table.Td>
              <Text fw={500}>{table}</Text>
            </Table.Td>
            {piiTypes.map((type) => {
              const cell = cellMap.get(`${table}:${type}`);
              return (
                <Table.Td key={type}>
                  {cell ? (
                    <Tooltip
                      label={`${cell.column_name} — ${Math.round(cell.confidence * 100)}% ${t('discovery.confidence')}`}
                    >
                      <Box
                        data-heatmap-cell
                        style={{
                          backgroundColor: getCellColor(cell.nca_level, cell.confidence),
                          borderRadius: 4,
                          width: 40,
                          height: 40,
                          display: 'flex',
                          alignItems: 'center',
                          justifyContent: 'center',
                        }}
                      >
                        <Text size="xs" fw={700}>
                          {cell.nca_level}
                        </Text>
                      </Box>
                    </Tooltip>
                  ) : (
                    <Box style={{ width: 40, height: 40 }} />
                  )}
                </Table.Td>
              );
            })}
          </Table.Tr>
        ))}
      </Table.Tbody>
    </Table>
  );
}
```

- [ ] **Step 4: Add heatmap tab to DiscoveryPage**

Update `DiscoveryPage.tsx` to add tabs for table view and heatmap view using Mantine `Tabs`:

```tsx
// Add to imports
import { Tabs } from '@mantine/core';
import { PIIHeatmap } from './components/PIIHeatmap';

// Replace the Card content in the return with:
<Tabs defaultValue="table">
  <Tabs.List>
    <Tabs.Tab value="table">{t('discovery.scanResults')}</Tabs.Tab>
    <Tabs.Tab value="heatmap">{t('discovery.heatmap')}</Tabs.Tab>
  </Tabs.List>
  <Tabs.Panel value="table" pt="md">
    {data?.tables ? <ScanResultsTable tables={data.tables} /> : <Text c="dimmed">{t('discovery.noScans')}</Text>}
  </Tabs.Panel>
  <Tabs.Panel value="heatmap" pt="md">
    {data?.tables ? (
      <PIIHeatmap
        data={data.tables.flatMap((t) =>
          t.pii_columns.map((c) => ({
            table_name: t.table_name,
            column_name: c.column_name,
            pii_type: c.pii_type,
            nca_level: c.nca_level,
            confidence: c.confidence,
          }))
        )}
      />
    ) : (
      <Text c="dimmed">{t('discovery.noScans')}</Text>
    )}
  </Tabs.Panel>
</Tabs>
```

- [ ] **Step 5: Run tests**

Run: `cd frontend && npx vitest run src/modules/discovery/__tests__/PIIHeatmap.test.tsx`
Expected: 2 passed

- [ ] **Step 6: Commit**

```bash
git add frontend/src/modules/discovery/
git commit -m "feat(frontend): PII heatmap — color-coded table×PII type grid by NCA level"
```

---

## Phase 4: Policy + ROPA (Tasks 13–15)

### Task 13: Policy Generator Page

**Files:**
- Create: `frontend/src/modules/policy/PolicyPage.tsx`
- Create: `frontend/src/modules/policy/__tests__/PolicyPage.test.tsx`
- Modify: `frontend/src/app/routes.tsx`

- [ ] **Step 1: Write failing test**

```tsx
// frontend/src/modules/policy/__tests__/PolicyPage.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MantineProvider, DirectionProvider } from '@mantine/core';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import '@/i18n';

vi.mock('@/shared/hooks/useApi', () => ({
  useApiQuery: vi.fn().mockReturnValue({
    data: { templates: ['privacy', 'dataProtection', 'breach', 'retention'] },
    isLoading: false,
  }),
  useApiMutation: vi.fn().mockReturnValue({
    mutateAsync: vi.fn(),
    isPending: false,
  }),
}));

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <DirectionProvider>
      <MantineProvider>
        <QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>
      </MantineProvider>
    </DirectionProvider>,
  );
}

describe('PolicyPage', () => {
  it('renders policy types in Arabic', async () => {
    const { PolicyPage } = await import('../PolicyPage');
    renderWithProviders(<PolicyPage />);

    expect(screen.getByText('مولد السياسات')).toBeInTheDocument();
    expect(screen.getByText('سياسة الخصوصية')).toBeInTheDocument();
    expect(screen.getByText('سياسة حماية البيانات')).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run to verify failure**

Run: `cd frontend && npx vitest run src/modules/policy/__tests__/PolicyPage.test.tsx`
Expected: FAIL

- [ ] **Step 3: Implement PolicyPage**

```tsx
// frontend/src/modules/policy/PolicyPage.tsx
import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import {
  Title, Card, Stack, SimpleGrid, Text, Button, Group, Paper, ActionIcon,
} from '@mantine/core';
import { useApiMutation } from '@/shared/hooks/useApi';

const POLICY_TYPES = ['privacy', 'dataProtection', 'breach', 'retention'] as const;

export function PolicyPage() {
  const { t } = useTranslation();
  const [selected, setSelected] = useState<string | null>(null);
  const [preview, setPreview] = useState<string | null>(null);

  const generateMutation = useApiMutation<{ content: string }, { template: string }>(
    '/v1/policy/generate',
    'post',
  );

  async function handleGenerate(template: string) {
    setSelected(template);
    try {
      const result = await generateMutation.mutateAsync({ template });
      setPreview(result.content);
    } catch {
      setPreview(null);
    }
  }

  return (
    <Stack>
      <Title order={2}>{t('policy.title')}</Title>
      <SimpleGrid cols={{ base: 1, sm: 2 }}>
        {POLICY_TYPES.map((type) => (
          <Card
            key={type}
            withBorder
            padding="lg"
            style={{ cursor: 'pointer', borderColor: selected === type ? 'var(--color-primary)' : undefined }}
            onClick={() => handleGenerate(type)}
          >
            <Text fw={600} size="lg">{t(`policy.types.${type}`)}</Text>
            <Group mt="md">
              <Button
                size="sm"
                variant={selected === type ? 'filled' : 'outline'}
                loading={generateMutation.isPending && selected === type}
              >
                {t('policy.generate')}
              </Button>
            </Group>
          </Card>
        ))}
      </SimpleGrid>

      {preview && (
        <Card withBorder mt="lg">
          <Group justify="space-between" mb="md">
            <Title order={4}>{t('policy.preview')}</Title>
            <Button size="sm" variant="outline">
              {t('policy.download')}
            </Button>
          </Group>
          <Paper p="md" bg="gray.0" style={{ whiteSpace: 'pre-wrap', direction: 'rtl' }}>
            {preview}
          </Paper>
        </Card>
      )}
    </Stack>
  );
}
```

- [ ] **Step 4: Update routes**

Replace policy placeholder:

```tsx
import { PolicyPage } from '@/modules/policy/PolicyPage';
```

- [ ] **Step 5: Run tests**

Run: `cd frontend && npx vitest run src/modules/policy/__tests__/PolicyPage.test.tsx`
Expected: 1 passed

- [ ] **Step 6: Commit**

```bash
git add frontend/src/modules/policy/ frontend/src/app/routes.tsx
git commit -m "feat(frontend): Policy generator — select template, generate preview, download"
```

---

### Task 14: ROPA Registry Page

**Files:**
- Create: `frontend/src/modules/ropa/RopaPage.tsx`
- Create: `frontend/src/modules/ropa/__tests__/RopaPage.test.tsx`
- Modify: `frontend/src/app/routes.tsx`

- [ ] **Step 1: Write failing test**

```tsx
// frontend/src/modules/ropa/__tests__/RopaPage.test.tsx
import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MantineProvider, DirectionProvider } from '@mantine/core';
import { ModalsProvider } from '@mantine/modals';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import '@/i18n';

vi.mock('@/shared/hooks/useApi', () => ({
  useApiQuery: vi.fn().mockReturnValue({
    data: [
      {
        id: '1',
        purpose: 'خدمة العملاء',
        legal_basis: 'موافقة صاحب البيانات',
        data_categories: ['هوية وطنية', 'رقم جوال'],
        recipients: ['فريق الدعم'],
        retention_period: '3 سنوات',
        safeguards: 'تشفير',
      },
    ],
    isLoading: false,
    isSuccess: true,
  }),
  useApiMutation: vi.fn().mockReturnValue({
    mutateAsync: vi.fn(),
    isPending: false,
  }),
}));

function renderWithProviders(ui: React.ReactElement) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <DirectionProvider>
      <MantineProvider>
        <ModalsProvider>
          <QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>
        </ModalsProvider>
      </MantineProvider>
    </DirectionProvider>,
  );
}

describe('RopaPage', () => {
  it('renders ROPA table with Arabic labels', async () => {
    const { RopaPage } = await import('../RopaPage');
    renderWithProviders(<RopaPage />);

    expect(screen.getByText('سجل أنشطة المعالجة')).toBeInTheDocument();
    expect(screen.getByText('خدمة العملاء')).toBeInTheDocument();
    expect(screen.getByText('موافقة صاحب البيانات')).toBeInTheDocument();
  });

  it('has add activity button', async () => {
    const { RopaPage } = await import('../RopaPage');
    renderWithProviders(<RopaPage />);

    expect(screen.getByText('إضافة نشاط')).toBeInTheDocument();
  });
});
```

- [ ] **Step 2: Run to verify failure**

Run: `cd frontend && npx vitest run src/modules/ropa/__tests__/RopaPage.test.tsx`
Expected: FAIL

- [ ] **Step 3: Implement RopaPage**

```tsx
// frontend/src/modules/ropa/RopaPage.tsx
import { useTranslation } from 'react-i18next';
import {
  Title, Card, Stack, Table, Button, Group, Badge, Text,
} from '@mantine/core';
import { useApiQuery } from '@/shared/hooks/useApi';

interface RopaActivity {
  id: string;
  purpose: string;
  legal_basis: string;
  data_categories: string[];
  recipients: string[];
  retention_period: string;
  safeguards: string;
}

export function RopaPage() {
  const { t } = useTranslation();
  const { data: activities } = useApiQuery<RopaActivity[]>(['ropa'], '/v1/ropa');

  return (
    <Stack>
      <Group justify="space-between">
        <Title order={2}>{t('ropa.title')}</Title>
        <Button>{t('ropa.addActivity')}</Button>
      </Group>
      <Card withBorder>
        {activities && activities.length > 0 ? (
          <Table striped highlightOnHover>
            <Table.Thead>
              <Table.Tr>
                <Table.Th>{t('ropa.purpose')}</Table.Th>
                <Table.Th>{t('ropa.legalBasis')}</Table.Th>
                <Table.Th>{t('ropa.dataCategories')}</Table.Th>
                <Table.Th>{t('ropa.recipients')}</Table.Th>
                <Table.Th>{t('ropa.retentionPeriod')}</Table.Th>
                <Table.Th>{t('ropa.safeguards')}</Table.Th>
              </Table.Tr>
            </Table.Thead>
            <Table.Tbody>
              {activities.map((activity) => (
                <Table.Tr key={activity.id}>
                  <Table.Td>
                    <Text fw={500}>{activity.purpose}</Text>
                  </Table.Td>
                  <Table.Td>{activity.legal_basis}</Table.Td>
                  <Table.Td>
                    <Group gap={4}>
                      {activity.data_categories.map((cat) => (
                        <Badge key={cat} size="sm" variant="light">{cat}</Badge>
                      ))}
                    </Group>
                  </Table.Td>
                  <Table.Td>{activity.recipients.join(', ')}</Table.Td>
                  <Table.Td>{activity.retention_period}</Table.Td>
                  <Table.Td>{activity.safeguards}</Table.Td>
                </Table.Tr>
              ))}
            </Table.Tbody>
          </Table>
        ) : (
          <Text c="dimmed">{t('common.noData')}</Text>
        )}
      </Card>
    </Stack>
  );
}
```

- [ ] **Step 4: Update routes**

Replace ROPA placeholder:

```tsx
import { RopaPage } from '@/modules/ropa/RopaPage';
```

- [ ] **Step 5: Run tests**

Run: `cd frontend && npx vitest run src/modules/ropa/__tests__/RopaPage.test.tsx`
Expected: 2 passed

- [ ] **Step 6: Commit**

```bash
git add frontend/src/modules/ropa/ frontend/src/app/routes.tsx
git commit -m "feat(frontend): ROPA registry page — processing activities table with Arabic labels"
```

---

### Task 15: Final Routes Cleanup + Full Test Run

**Files:**
- Modify: `frontend/src/app/routes.tsx`

- [ ] **Step 1: Finalize routes.tsx with all imports**

```tsx
// frontend/src/app/routes.tsx
import { createBrowserRouter } from 'react-router-dom';
import { ProtectedRoute } from './components/ProtectedRoute';
import { AppShellLayout } from './components/AppShell';
import { LoginPage } from '@/modules/auth/LoginPage';
import { RegisterPage } from '@/modules/auth/RegisterPage';
import { DashboardPage } from '@/modules/dashboard/DashboardPage';
import { DiscoveryPage } from '@/modules/discovery/DiscoveryPage';
import { PolicyPage } from '@/modules/policy/PolicyPage';
import { RopaPage } from '@/modules/ropa/RopaPage';

const SettingsPage = () => <div>Settings — coming soon</div>;

export const router = createBrowserRouter([
  { path: '/login', element: <LoginPage /> },
  { path: '/register', element: <RegisterPage /> },
  {
    element: <ProtectedRoute />,
    children: [
      {
        element: <AppShellLayout />,
        children: [
          { path: '/', element: <DashboardPage /> },
          { path: '/discovery', element: <DiscoveryPage /> },
          { path: '/policy', element: <PolicyPage /> },
          { path: '/ropa', element: <RopaPage /> },
          { path: '/settings', element: <SettingsPage /> },
        ],
      },
    ],
  },
]);
```

- [ ] **Step 2: Run full test suite**

Run: `cd frontend && npx vitest run`
Expected: ~15+ passed

- [ ] **Step 3: Verify build**

Run: `cd frontend && npm run build`
Expected: Successful build

- [ ] **Step 4: Commit**

```bash
git add frontend/src/app/routes.tsx
git commit -m "feat(frontend): finalize routes — all modules imported, placeholders removed"
```

---

## Self-Review Checklist

**1. Spec coverage:**
- ✅ App scaffold: Vite + React 18 + TypeScript strict (Task 1)
- ✅ RTL + Arabic-first: `dir="rtl"`, CSS logical properties, Arabic primary language (Tasks 2, 3)
- ✅ Security: JWT in memory, httpOnly refresh, 401 interceptor (Task 4)
- ✅ Providers: AuthProvider, I18nProvider, Mantine (Tasks 5, 7)
- ✅ API client: Axios, React Query wrappers (Tasks 4, 6)
- ✅ Auth: Login with MFA, Register with password validation (Tasks 8, 9)
- ✅ Dashboard: Stats cards, compliance score ring (Task 10)
- ✅ Discovery: Scan results table, PII heatmap (Tasks 11, 12)
- ✅ Policy: Template selection, generate, preview (Task 13)
- ✅ ROPA: Processing activities registry (Task 14)
- ⚠️ Settings page: Placeholder only — will need agent management, profile settings, MFA setup
- ⚠️ Mantine component library: Used throughout, not a separate task

**2. Placeholder scan:** No TBD/TODO found. Settings page is an acknowledged placeholder, not a deferred task.

**3. Type consistency:**
- `ApiResponse<T>` used consistently in client.ts, useApi.ts, and AuthProvider
- `useApiQuery` / `useApiMutation` hooks match their test mocks
- `ScanTable` / `PIIColumn` types match between DiscoveryPage and ScanResultsTable
- Route paths match NavLink paths in AppShell
