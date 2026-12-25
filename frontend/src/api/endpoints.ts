import { api } from './client';
import type {
  Admin,
  AdminAuthResponse,
  AdminPasswordRequest,
  AnalyticsQuery,
  AnalyticsResponse,
  AuthCredentials,
  AuthResponse,
  Category,
  CategoryCreate,
  CategoryUpdate,
  ChangePasswordRequest,
  OkResponse,
  Record,
  RecordCreate,
  RecordQuery,
  RecordUpdate,
  SecuritiesAnalyticsResponse,
  SecuritiesImportResult,
  SecurityRecord,
  SecurityRecordCreate,
  SecurityRecordUpdate,
  SecurityType,
  User,
} from '../types/api';

/** Мелкая утилита для query-параметров (без небезопасной конкатенации) */
function toQuery(params: object): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value === undefined || value === null) continue;
    search.set(key, String(value));
  }
  const s = search.toString();
  return s ? `?${s}` : '';
}

// ===== Аутентификация (пользователь) =====
export async function register(payload: AuthCredentials): Promise<AuthResponse> {
  const { data } = await api.post<AuthResponse>('/auth/register', payload);
  return data;
}

export async function login(payload: AuthCredentials): Promise<AuthResponse> {
  const { data } = await api.post<AuthResponse>('/auth/login', payload);
  return data;
}

export async function logout(): Promise<OkResponse> {
  const { data } = await api.post<OkResponse>('/auth/logout');
  return data;
}

export async function me(): Promise<User> {
  const { data } = await api.get<User>('/me');
  return data;
}

export async function changePassword(payload: ChangePasswordRequest): Promise<OkResponse> {
  const { data } = await api.post<OkResponse>('/auth/change-password', payload);
  return data;
}

// ===== Категории =====
export async function listCategories(): Promise<Category[]> {
  const { data } = await api.get<Category[]>('/categories');
  return data;
}

export async function createCategory(payload: CategoryCreate): Promise<Category> {
  const { data } = await api.post<Category>('/categories', payload);
  return data;
}

export async function updateCategory(id: number, payload: CategoryUpdate): Promise<Category> {
  const { data } = await api.patch<Category>(`/categories/${id}`, payload);
  return data;
}

export async function deleteCategory(id: number): Promise<OkResponse> {
  const { data } = await api.delete<OkResponse>(`/categories/${id}`);
  return data;
}

export async function restoreCategory(id: number): Promise<OkResponse> {
  const { data } = await api.post<OkResponse>(`/categories/${id}/restore`);
  return data;
}

// ===== Записи =====
export async function listRecords(query: RecordQuery = {}): Promise<Record[]> {
  const { data } = await api.get<Record[]>(`/records${toQuery(query)}`);
  return data;
}

export async function createRecord(payload: RecordCreate): Promise<Record> {
  const { data } = await api.post<Record>('/records', payload);
  return data;
}

export async function updateRecord(id: number, payload: RecordUpdate): Promise<Record> {
  const { data } = await api.patch<Record>(`/records/${id}`, payload);
  return data;
}

export async function deleteRecord(id: number): Promise<OkResponse> {
  const { data } = await api.delete<OkResponse>(`/records/${id}`);
  return data;
}

// ===== Аналитика =====
export async function getAnalytics(query: AnalyticsQuery): Promise<AnalyticsResponse> {
  const { data } = await api.get<AnalyticsResponse>(`/analytics${toQuery(query)}`);
  return data;
}

// ===== Ценные бумаги =====
export async function listSecurityTypes(): Promise<SecurityType[]> {
  const { data } = await api.get<SecurityType[]>('/securities/types');
  return data;
}

export async function listSecurityRecords(): Promise<SecurityRecord[]> {
  const { data } = await api.get<SecurityRecord[]>('/securities/records');
  return data;
}

export async function createSecurityRecord(payload: SecurityRecordCreate): Promise<SecurityRecord> {
  const { data } = await api.post<SecurityRecord>('/securities/records', payload);
  return data;
}

export async function updateSecurityRecord(
  id: number,
  payload: SecurityRecordUpdate,
): Promise<SecurityRecord> {
  const { data } = await api.patch<SecurityRecord>(`/securities/records/${id}`, payload);
  return data;
}

export async function getSecuritiesAnalytics(
  query: AnalyticsQuery,
): Promise<SecuritiesAnalyticsResponse> {
  const { data } = await api.get<SecuritiesAnalyticsResponse>(`/securities/analytics${toQuery(query)}`);
  return data;
}

export async function exportSecurityRecordsCsv(): Promise<Blob> {
  const { data } = await api.get<Blob>('/securities/export', { responseType: 'blob' });
  return data;
}

export async function importSecurityRecordsCsv(file: File): Promise<SecuritiesImportResult> {
  const form = new FormData();
  form.append('file', file);
  const { data } = await api.post<SecuritiesImportResult>('/securities/import', form);
  return data;
}

// ===== Админ (отдельная сущность) =====
export async function adminLogin(payload: AuthCredentials): Promise<AdminAuthResponse> {
  const { data } = await api.post<AdminAuthResponse>('/admin/auth/login', payload);
  return data;
}

export async function adminLogout(): Promise<OkResponse> {
  const { data } = await api.post<OkResponse>('/admin/auth/logout');
  return data;
}

export async function adminMe(): Promise<Admin> {
  const { data } = await api.get<Admin>('/admin/me');
  return data;
}

export async function adminListUsers(): Promise<User[]> {
  const { data } = await api.get<User[]>('/admin/users');
  return data;
}

export async function adminSetPassword(userId: string, payload: AdminPasswordRequest): Promise<OkResponse> {
  const { data } = await api.post<OkResponse>(`/admin/users/${userId}/password`, payload);
  return data;
}
