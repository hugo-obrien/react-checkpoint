import { create } from 'zustand';
import type { AnalyticsQuery, AnalyticsResponse, Period } from '../types/api';
import { asError, asSuccess, errorMessage, initialLoading, type AsyncState } from '../types/async';
import * as api from '../api/endpoints';

interface AnalyticsStore {
  analytics: AsyncState<AnalyticsResponse>;
  /** Единый период для всех графиков */
  period: Period;
  setPeriod: (period: Period) => void;
  fetch: (period?: Period) => Promise<void>;
  clear: () => void;
}

const DEFAULT_PERIOD: Period = { preset: 'last_30_days', from: null, to: null };

export const useAnalyticsStore = create<AnalyticsStore>((set, get) => ({
  analytics: initialLoading(),
  period: DEFAULT_PERIOD,

  setPeriod: (period) => set({ period }),

  fetch: async (period) => {
    const target = period ?? get().period;
    set({ analytics: initialLoading() });
    try {
      const query: AnalyticsQuery = {
        preset: target.preset,
        from: target.from,
        to: target.to,
      };
      const data = await api.getAnalytics(query);
      set({ analytics: asSuccess(data), period: data.period ?? target });
    } catch (err) {
      set({ analytics: asError(errorMessage(err)) });
    }
  },

  clear: () => set({ analytics: initialLoading() }),
}));
