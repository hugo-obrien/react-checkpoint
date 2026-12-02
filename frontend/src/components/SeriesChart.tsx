import { useMemo, useState } from 'react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { CategorySeries } from '../types/api';
import { mergeSeries } from './chartsUtils';

interface SeriesChartProps {
  title: string;
  description: string;
  series: CategorySeries[];
  valueFormatter?: (value: number) => string;
}

/** Форматтер по умолчанию */
function defaultFormatter(value: number): string {
  return value.toLocaleString('ru-RU');
}

/**
 * Линейный график по сериям категорий с переключаемыми линиями.
 * Каждая серия = одна линия (цвет из series.color).
 * Invisible lines можно включать/выключать кликом по легенде-кнопкам.
 */
export function SeriesChart({ title, description, series, valueFormatter = defaultFormatter }: SeriesChartProps) {
  const allNames = useMemo(() => series.map((s) => s.name), [series]);
  const [hidden, setHidden] = useState<Set<string>>(new Set());

  // Если set скрытых ссылок изменился (набор серий), синхронизируем
  const colorMap = useMemo(() => {
    const m = new Map<string, string>();
    for (const s of series) m.set(s.name, s.color);
    return m;
  }, [series]);

  const data = useMemo(() => mergeSeries(series), [series]);
  // «Все категории» обычно id=0 — логируем для отладки
  const visibleSeries = series.filter((s) => !hidden.has(s.name));

  const toggle = (name: string) => {
    setHidden((prev) => {
      const next = new Set(prev);
      if (next.has(name)) next.delete(name);
      else next.add(name);
      return next;
    });
  };

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="text-lg font-semibold text-slate-800">{title}</h3>
      <p className="text-sm text-slate-500 mb-3">{description}</p>

      <div className="mb-3 flex flex-wrap gap-2">
        {allNames.map((name) => {
          const isHidden = hidden.has(name);
          const color = colorMap.get(name) ?? '#64748b';
          return (
            <button
              key={name}
              type="button"
              onClick={() => toggle(name)}
              className={`flex items-center gap-2 rounded-full border px-3 py-1 text-xs transition ${
                isHidden
                  ? 'border-slate-200 bg-slate-50 text-slate-400 line-through'
                  : 'border-slate-300 bg-white text-slate-700'
              }`}
            >
              <span className="h-3 w-3 rounded-full" style={{ backgroundColor: isHidden ? '#cbd5e1' : color }} />
              {name}
            </button>
          );
        })}
      </div>

      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 8, right: 16, bottom: 8, left: 8 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="date" tick={{ fontSize: 12, fill: '#64748b' }} />
            <YAxis tick={{ fontSize: 12, fill: '#64748b' }} tickFormatter={(v: number) => valueFormatter(v)} />
            <Tooltip formatter={(value: unknown) => valueFormatter(Number(value))} />
            <Legend />
            {visibleSeries.map((s) => (
              <Line
                key={s.name}
                type="monotone"
                dataKey={s.name}
                name={s.name}
                stroke={s.color}
                strokeWidth={2}
                dot={false}
                isAnimationActive={false}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
