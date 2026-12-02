import { useMemo } from 'react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { ChartPoint } from '../types/api';

export function formatRuble(value: number): string {
  return value.toLocaleString('ru-RU');
}

interface TotalChartProps {
  title: string;
  description: string;
  points: ChartPoint[];
}
/** Общий график по всем накоплениям (одна линия = «Все категории»). */
export function TotalChart({ title, description, points }: TotalChartProps) {
  const data = useMemo(() => [...points], [points]);

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="text-lg font-semibold text-slate-800">{title}</h3>
      <p className="text-sm text-slate-500 mb-3">{description}</p>
      <div className="h-72 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <AreaChart data={data} margin={{ top: 8, right: 16, bottom: 8, left: 8 }}>
            <defs>
              <linearGradient id="totalGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#2563eb" stopOpacity={0.4} />
                <stop offset="95%" stopColor="#2563eb" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
            <XAxis dataKey="date" tick={{ fontSize: 12, fill: '#64748b' }} />
            <YAxis tick={{ fontSize: 12, fill: '#64748b' }} tickFormatter={(v: number) => formatRuble(v)} />
            <Tooltip formatter={(value: unknown) => formatRuble(Number(value))} />
            <Area
              type="monotone"
              dataKey="value"
              name="Баланс"
              stroke="#2563eb"
              strokeWidth={2}
              fill="url(#totalGradient)"
              isAnimationActive={false}
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
