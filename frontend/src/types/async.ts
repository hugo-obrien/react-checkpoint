// Паттерн состояния запроса: дискриминированный union loading / error / success
export type AsyncState<T> =
  | { status: 'loading' }
  | { status: 'error'; error: string }
  | { status: 'success'; data: T };

/** Начальное состояние — загрузка */
export const initialLoading = <T,>(): AsyncState<T> => ({ status: 'loading' });

/** Создать состояние успеха */
export const asSuccess = <T,>(data: T): AsyncState<T> => ({ status: 'success', data });

/** Создать состояние ошибки из текста */
export const asError = <T,>(error: string): AsyncState<T> => ({ status: 'error', error });

/** Является ли ошибка HTTP 401 (неавторизован) */
export function isUnauthorized(err: unknown): boolean {
  if (typeof err === 'object' && err !== null) {
    const status = (err as { response?: { status?: unknown } }).response?.status;
    return status === 401;
  }
  return false;
}

/** Вытащить текст ошибки из неизвестной ошибки (axios/FastAPI) */
export function errorMessage(err: unknown): string {
  if (typeof err === 'object' && err !== null) {
    const e = err as { response?: { data?: { detail?: unknown } }; message?: unknown };
    const detail = e.response?.data?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) {
      const str = detail
        .map((d) => (typeof d === 'object' && d !== null ? JSON.stringify(d) : String(d)))
        .join('; ');
      if (str) return str;
    }
    if (typeof e.message === 'string' && e.message) return e.message;
  }
  if (typeof err === 'string') return err;
  return 'Неизвестная ошибка';
}
