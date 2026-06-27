import axios from 'axios';
import type { InternalAxiosRequestConfig } from 'axios';
import type { ApiResponse } from './types';

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? '',
  withCredentials: true,
});

let accessToken: string | null = null;

export function setAccessToken(token: string | null) {
  accessToken = token;
}

export function getAccessToken() {
  return accessToken;
}

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  if (accessToken) {
    config.headers.Authorization = `Bearer ${accessToken}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean };
    const isRefreshRequest = originalRequest.url?.includes('/auth/refresh');
    if (error.response?.status === 401 && !originalRequest._retry && !isRefreshRequest) {
      originalRequest._retry = true;
      try {
        const response = await api.post<ApiResponse<{ access_token: string }>>('/api/v1/auth/refresh');
        const token = response.data.data?.access_token;
        if (token) {
          setAccessToken(token);
          originalRequest.headers.Authorization = `Bearer ${token}`;
          return api(originalRequest);
        }
      } catch {
        setAccessToken(null);
      }
    }
    return Promise.reject(error);
  },
);

export async function getApi<T>(url: string): Promise<T> {
  const response = await api.get<ApiResponse<T>>(url);
  if (response.data.error) throw new Error(response.data.error.message);
  if (response.data.data === null) throw new Error('API returned no data');
  return response.data.data;
}

export async function postApi<T, P>(url: string, payload: P): Promise<T> {
  const response = await api.post<ApiResponse<T>>(url, payload);
  if (response.data.error) throw new Error(response.data.error.message);
  if (response.data.data === null) throw new Error('API returned no data');
  return response.data.data;
}
