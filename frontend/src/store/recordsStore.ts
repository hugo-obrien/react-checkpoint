import { create } from 'zustand';
import type { Record, RecordCreate, RecordQuery, RecordUpdate } from '../types/api';
import { asError, asSuccess, errorMessage, initialLoading, type AsyncState } from '../types/async';
import * as api from '../api/endpoints';

interface RecordsState {
  records: AsyncState<Record[]>;
  fetch: (query?: RecordQuery) => Promise<void>;
  add: (payload: RecordCreate) => Promise<Record>;
  edit: (id: number, payload: RecordUpdate) => Promise<Record>;
  remove: (id: number) => Promise<void>;
  clear: () => void;
}

export const useRecordsStore = create<RecordsState>((set, get) => ({
  records: initialLoading(),

  fetch: async (query) => {
    set({ records: initialLoading() });
    try {
      const data = await api.listRecords(query);
      set({ records: asSuccess(data) });
    } catch (err) {
      set({ records: asError(errorMessage(err)) });
    }
  },

  add: async (payload) => {
    const created = await api.createRecord(payload);
    const current = get().records;
    if (current.status === 'success') {
      set({ records: asSuccess([...current.data, created]) });
    }
    return created;
  },

  edit: async (id, payload) => {
    const updated = await api.updateRecord(id, payload);
    const current = get().records;
    if (current.status === 'success') {
      set({ records: asSuccess(current.data.map((r) => (r.id === id ? updated : r))) });
    }
    return updated;
  },

  remove: async (id) => {
    await api.deleteRecord(id);
    const current = get().records;
    if (current.status === 'success') {
      set({ records: asSuccess(current.data.filter((r) => r.id !== id)) });
    }
  },

  clear: () => set({ records: initialLoading() }),
}));
