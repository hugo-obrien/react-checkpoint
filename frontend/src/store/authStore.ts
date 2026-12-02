import { create } from 'zustand';
import type { User, Admin, AuthCredentials } from '../types/api';
import { isUnauthorized } from '../types/async';
import * as userApi from '../api/endpoints';

interface AuthState {
  user: User | null;
  admin: Admin | null;
  status: 'idle' | 'loading' | 'authenticated' | 'guest' | 'error';
  error: string | null;
  /** Загрузить текущего пользователя/админа через /me */
  fetchUser: () => Promise<void>;
  fetchAdmin: () => Promise<void>;
  loginUser: (credentials: AuthCredentials) => Promise<boolean>;
  loginAdmin: (credentials: AuthCredentials) => Promise<boolean>;
  registerUser: (credentials: AuthCredentials) => Promise<boolean>;
  logout: () => Promise<void>;
  clearError: () => void;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  user: null,
  admin: null,
  status: 'idle',
  error: null,

  fetchUser: async () => {
    set({ status: 'loading', error: null });
    try {
      const user = await userApi.me();
      set({ user, admin: null, status: 'authenticated' });
    } catch (err) {
      if (isUnauthorized(err)) {
        set({ user: null, admin: null, status: 'guest' });
      } else {
        set({ status: 'error', error: 'Не удалось загрузить профиль' });
      }
    }
  },

  fetchAdmin: async () => {
    set({ status: 'loading', error: null });
    try {
      const admin = await userApi.adminMe();
      set({ admin, user: null, status: 'authenticated' });
    } catch (err) {
      if (isUnauthorized(err)) {
        set({ admin: null, user: null, status: 'guest' });
      } else {
        set({ status: 'error', error: 'Не удалось загрузить админ-профиль' });
      }
    }
  },

  loginUser: async (credentials) => {
    set({ status: 'loading', error: null });
    try {
      const { user } = await userApi.login(credentials);
      set({ user, admin: null, status: 'authenticated' });
      return true;
    } catch (err) {
      set({ status: 'error', error: 'Неверный логин или пароль' });
      return false;
    }
  },

  loginAdmin: async (credentials) => {
    set({ status: 'loading', error: null });
    try {
      const { admin } = await userApi.adminLogin(credentials);
      set({ admin, user: null, status: 'authenticated' });
      return true;
    } catch (err) {
      set({ status: 'error', error: 'Неверный логин или пароль' });
      return false;
    }
  },

  registerUser: async (credentials) => {
    set({ status: 'loading', error: null });
    try {
      const { user } = await userApi.register(credentials);
      set({ user, admin: null, status: 'authenticated' });
      return true;
    } catch (err) {
      set({ status: 'error', error: 'Не удалось зарегистрироваться' });
      return false;
    }
  },

  logout: async () => {
    try {
      if (get().admin) await userApi.adminLogout();
      else await userApi.logout();
    } catch {
      // cookie всё равно очищается на клиенте
    }
    set({ user: null, admin: null, status: 'guest' });
  },

  clearError: () => set({ error: null }),
}));
