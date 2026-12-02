import axios, { AxiosError, type AxiosResponse, type InternalAxiosRequestConfig } from 'axios';
import { errorMessage } from '../types/async';

/** Кука с CSRF-токеном (double-submit) */
const CSRF_COOKIE = 'csrf_token';
/** Заголовок, в который кладётся CSRF-токен на мутирующих запросах */
const CSRF_HEADER = 'X-CSRF-Token';

/** Достать значение cookie по имени */
export function getCookieString(name: string): string | null {
  const cookies = document.cookie.split(';');
  for (const cookie of cookies) {
    const [key, ...rest] = cookie.trim().split('=');
    if (key === name) return rest.join('=') || null;
  }
  return null;
}

/** Вызов при 401 — разлогин/редирект на /login */
function handleUnauthorized(): void {
  if (window.location.pathname.startsWith('/login')) return;
  window.location.href = '/login';
}

export const api = axios.create({
  baseURL: '/api',
  withCredentials: true,
});

// request-интерцептор: CSRF-токен на мутирующих методах
api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const method = (config.method ?? 'get').toLowerCase();
  if (method === 'post' || method === 'patch' || method === 'delete') {
    const token = getCookieString(CSRF_COOKIE);
    if (token) {
      config.headers = config.headers ?? {};
      config.headers.set(CSRF_HEADER, token);
    }
  }
  return config;
});

// response-интерцептор: 401 -> разлогин/редирект
api.interceptors.response.use(
  (response: AxiosResponse) => response,
  (error: AxiosError) => {
    const status = error.response?.status;
    if (status === 401) {
      // Не редиректим на странице логина, иначе цикл
      if (!window.location.pathname.startsWith('/login')) {
        handleUnauthorized();
      }
    }
    return Promise.reject(error);
  },
);

/** Нормализовать ошибку в читаемый текст */
export function getErrorMessage(err: unknown): string {
  return errorMessage(err);
}
