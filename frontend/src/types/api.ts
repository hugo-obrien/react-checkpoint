// TS-интерфейсы, зеркалящие Pydantic-схемы из docs/api-contract.md

/** Пользователь (User) */
export interface User {
  id: string;
  login: string;
  created_at: string;
}

/** Админ — отдельная сущность */
export interface Admin {
  id: string;
  login: string;
  created_at: string;
}

/** Категория накоплений */
export interface Category {
  id: number;
  name: string;
  color: string; // hex, для линий графиков
  owner_id: string; // User.id
  is_deleted: boolean;
  created_at: string;
}

/** Запись накоплений */
export interface Record {
  id: number;
  date: string; // YYYY-MM-DD
  category_id: number;
  balance: number; // абсолютный баланс на дату
  deposit: number; // ручное пополнение за дату
  withdrawal: number; // вывод средств за дату
  is_deleted: boolean;
  owner_id: string;
}

/** Пресет периода: единый для всех графиков */
export type PeriodPreset =
  | 'this_week'
  | 'this_month'
  | 'this_year'
  | 'last_7_days'
  | 'last_30_days'
  | 'last_365_days'
  | 'all_time';

/** Период (единый для всех графиков) */
export interface Period {
  preset: PeriodPreset | null;
  from: string | null; // ISO-дата
  to: string | null; // ISO-дата
}

/** Точка на графике */
export interface ChartPoint {
  date: string; // ISO-дата
  value: number;
}

/** Серия по категории (или «все категории» с id=0) */
export interface CategorySeries {
  category_id: number;
  name: string;
  color: string;
  points: ChartPoint[];
}

/** Единый ответ аналитики для всех графиков */
export interface AnalyticsResponse {
  period: Period;
  total: ChartPoint[]; // 1. Общий баланс по всем накоплениям
  profit_absolute: CategorySeries[]; // 2. Прибыль в абсолютных значениях
  profit_relative: CategorySeries[]; // 3. Прибыль в относительных значениях
  cumulative: CategorySeries[]; // 4. Накопительный (кумулятивный)
}

/** Вид ценной бумаги (акция, облигация и т.п.) */
export interface SecurityType {
  id: number;
  name: string;
  color: string;
  owner_id: string;
  created_at: string;
}

/** Запись учёта ценной бумаги: количество и стоимость за единицу на дату */
export interface SecurityRecord {
  id: number;
  date: string; // YYYY-MM-DD
  security_id: number;
  security_name: string;
  quantity: number;
  price: number;
  owner_id: string;
}

/** Тело для создания записи ценной бумаги */
export interface SecurityRecordCreate {
  date: string;
  security_name: string;
  quantity: number;
  price: number;
}

/** Тело для обновления записи ценной бумаги */
export interface SecurityRecordUpdate {
  date?: string;
  security_name?: string;
  quantity?: number;
  price?: number;
}

/** Серия стоимости одной ценной бумаги */
export interface SecuritySeries {
  security_id: number;
  name: string;
  color: string;
  points: ChartPoint[];
}

/** Ответ аналитики по ценным бумагам */
export interface SecuritiesAnalyticsResponse {
  period: Period;
  by_security: SecuritySeries[];
  total: ChartPoint[];
  flows: ChartPoint[];
  profit: ChartPoint[];
}

/** Результат импорта записей ценных бумаг из CSV */
export interface SecuritiesImportResult {
  created: number;
  updated: number;
}

/** Тело для создания записи */
export interface RecordCreate {
  date: string;
  category_id: number;
  balance: number;
  deposit: number;
  withdrawal: number;
}

/** Тело для обновления записи (все поля опциональны) */
export interface RecordUpdate {
  date?: string;
  category_id?: number;
  balance?: number;
  deposit?: number;
  withdrawal?: number;
}

/** Параметры запроса списка записей */
export interface RecordQuery {
  category_id?: number;
  from?: string;
  to?: string;
}

/** Параметры запроса аналитики */
export interface AnalyticsQuery {
  preset?: PeriodPreset | null;
  from?: string | null;
  to?: string | null;
}

/** Ответ «ok» для мутирующих эндпоинтов */
export interface OkResponse {
  ok: boolean;
}

/** Тело запроса на регистрацию/вход */
export interface AuthCredentials {
  login: string;
  password: string;
}

/** Тело запроса на смену пароля */
export interface ChangePasswordRequest {
  old_password: string;
  new_password: string;
}

/** Ответ на регистрацию/вход пользователя */
export interface AuthResponse {
  user: User;
}

/** Ответ на вход/регистрацию админа */
export interface AdminAuthResponse {
  admin: Admin;
}

/** Тело создания категории */
export interface CategoryCreate {
  name: string;
  color: string;
}

/** Тело обновления категории */
export interface CategoryUpdate {
  name?: string;
  color?: string;
}

/** Тело установки пароля пользователя админом */
export interface AdminPasswordRequest {
  new_password: string;
}
