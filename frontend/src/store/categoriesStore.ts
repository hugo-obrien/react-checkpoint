import { create } from 'zustand';
import type { Category, CategoryCreate, CategoryUpdate } from '../types/api';
import { asError, asSuccess, errorMessage, initialLoading, type AsyncState } from '../types/async';
import * as api from '../api/endpoints';

interface CategoriesState {
  categories: AsyncState<Category[]>;
  /** Загрузить список категорий */
  fetch: () => Promise<void>;
  /** Создать категорию */
  add: (payload: CategoryCreate) => Promise<Category>;
  /** Обновить категорию */
  edit: (id: number, payload: CategoryUpdate) => Promise<Category>;
  /** Удалить (пометить удалённой) категорию */
  remove: (id: number) => Promise<void>;
  /** Восстановить категорию */
  restore: (id: number) => Promise<void>;
  clear: () => void;
}

export const useCategoriesStore = create<CategoriesState>((set, get) => ({
  categories: initialLoading(),

  fetch: async () => {
    set({ categories: initialLoading() });
    try {
      const data = await api.listCategories();
      set({ categories: asSuccess(data) });
    } catch (err) {
      set({ categories: asError(errorMessage(err)) });
    }
  },

  add: async (payload) => {
    const created = await api.createCategory(payload);
    const current = get().categories;
    if (current.status === 'success') {
      set({ categories: asSuccess([...current.data, created]) });
    }
    return created;
  },

  edit: async (id, payload) => {
    const updated = await api.updateCategory(id, payload);
    const current = get().categories;
    if (current.status === 'success') {
      set({ categories: asSuccess(current.data.map((c) => (c.id === id ? updated : c))) });
    }
    return updated;
  },

  remove: async (id) => {
    await api.deleteCategory(id);
    const current = get().categories;
    if (current.status === 'success') {
      set({ categories: asSuccess(current.data.map((c) => (c.id === id ? { ...c, is_deleted: true } : c))) });
    }
  },

  restore: async (id) => {
    await api.restoreCategory(id);
    const current = get().categories;
    if (current.status === 'success') {
      set({ categories: asSuccess(current.data.map((c) => (c.id === id ? { ...c, is_deleted: false } : c))) });
    }
  },

  clear: () => set({ categories: initialLoading() }),
}));

/** Хелпер: получить массив категорий из store (или пусто) */
export function categoriesList(state: CategoriesState): Category[] {
  const c = state.categories;
  return c.status === 'success' ? c.data : [];
}