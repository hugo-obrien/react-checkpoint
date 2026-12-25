import { create } from 'zustand';
import type {
  AnalyticsQuery,
  Period,
  SecuritiesAnalyticsResponse,
  SecurityRecord,
  SecurityRecordCreate,
  SecurityRecordUpdate,
  SecurityType,
} from '../types/api';
import { asError, asSuccess, errorMessage, initialLoading, type AsyncState } from '../types/async';
import * as api from '../api/endpoints';

interface SecuritiesStore {
  records: AsyncState<SecurityRecord[]>;
  types: AsyncState<SecurityType[]>;
  analytics: AsyncState<SecuritiesAnalyticsResponse>;
  period: Period;
  setPeriod: (period: Period) => void;
  fetchRecords: () => Promise<void>;
  fetchTypes: () => Promise<void>;
  fetchAnalytics: (period?: Period) => Promise<void>;
  add: (payload: SecurityRecordCreate) => Promise<SecurityRecord>;
  edit: (id: number, payload: SecurityRecordUpdate) => Promise<SecurityRecord>;
  clear: () => void;
}

const DEFAULT_PERIOD: Period = { preset: 'last_30_days', from: null, to: null };

export const useSecuritiesStore = create<SecuritiesStore>((set, get) => ({
  records: initialLoading(),
  types: initialLoading(),
  analytics: initialLoading(),
  period: DEFAULT_PERIOD,

  setPeriod: (period) => set({ period }),

  fetchRecords: async () => {
    set({ records: initialLoading() });
    try {
      const data = await api.listSecurityRecords();
      set({ records: asSuccess(data) });
    } catch (err) {
      set({ records: asError(errorMessage(err)) });
    }
  },

  fetchTypes: async () => {
    set({ types: initialLoading() });
    try {
      const data = await api.listSecurityTypes();
      set({ types: asSuccess(data) });
    } catch (err) {
      set({ types: asError(errorMessage(err)) });
    }
  },

  fetchAnalytics: async (period) => {
    const target = period ?? get().period;
    set({ analytics: initialLoading() });
    try {
      const query: AnalyticsQuery = {
        preset: target.preset,
        from: target.from,
        to: target.to,
      };
      const data = await api.getSecuritiesAnalytics(query);
      set({ analytics: asSuccess(data), period: data.period ?? target });
    } catch (err) {
      set({ analytics: asError(errorMessage(err)) });
    }
  },

  add: async (payload) => {
    return api.createSecurityRecord(payload);
  },

  edit: async (id, payload) => {
    const updated = await api.updateSecurityRecord(id, payload);
    const current = get().records;
    if (current.status === 'success') {
      set({
        records: asSuccess(current.data.map((r) => (r.id === id ? updated : r))),
      });
    }
    return updated;
  },

  clear: () =>
    set({
      records: initialLoading(),
      types: initialLoading(),
      analytics: initialLoading(),
    }),
}));
