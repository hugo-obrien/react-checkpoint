import { useEffect } from 'react';
import { useAnalyticsStore } from '../store/analyticsStore';
import { AsyncBoundary } from '../components/AsyncBoundary';
import { PeriodSelect } from '../components/PeriodSelect';
import { SeriesChart } from '../components/SeriesChart';
import { TotalChart } from '../components/TotalChart';
import type { AnalyticsResponse } from '../types/api';

export function AnalyticsPage() {
  const analytics = useAnalyticsStore((s) => s.analytics);
  const period = useAnalyticsStore((s) => s.period);
  const setPeriod = useAnalyticsStore((s) => s.setPeriod);
  const fetch = useAnalyticsStore((s) => s.fetch);

  useEffect(() => {
    void fetch(period);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [period.preset, period.from, period.to]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-bold text-slate-800">Аналитика</h1>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <p className="mb-2 text-sm font-medium text-slate-600">Общий период для всех графиков</p>
        {analytics.status === 'success' ? (
          <PeriodSelect value={analytics.data.period} onChange={setPeriod} />
        ) : (
          <PeriodSelect value={period} onChange={setPeriod} />
        )}
      </div>

      <AsyncBoundary state={analytics}>
        {(data: AnalyticsResponse) => {
          const total = data.total ?? [];
          const profitAbs = data.profit_absolute ?? [];
          const profitRel = data.profit_relative ?? [];
          const cumulative = data.cumulative ?? [];
          const hasAny = total.length > 0 || profitAbs.length > 0 || profitRel.length > 0 || cumulative.length > 0;

          if (!hasAny) {
            return <p className="py-10 text-center text-slate-400">Нет данных за выбранный период.</p>;
          }

          return (
            <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
              <TotalChart title="Общий баланс по накоплениям" description="Сумма по всем категориям" points={total} />
              <SeriesChart
                title="Прибыль (абсолютная)"
                description="прибыль = баланс(d) − баланс(d−1) − (пополнение − вывод средств)"
                series={profitAbs}
              />
              <SeriesChart
                title="Прибыль (относительная)"
                description="прибыль по категории / баланс категории"
                series={profitRel}
              />
              <SeriesChart
                title="Накопительная прибыль"
                description="Кумулятивная прибыль в рамках выбранного периода"
                series={cumulative}
              />
            </div>
          );
        }}
      </AsyncBoundary>
    </div>
  );
}
