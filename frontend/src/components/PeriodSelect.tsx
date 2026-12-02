import { useEffect, useMemo, useState } from 'react';
import type { Period, PeriodPreset } from '../types/api';

interface PeriodSelectProps {
  value: Period;
  onChange: (period: Period) => void;
}

const PRESETS: { value: PeriodPreset; label: string }[] = [
  { value: 'this_week', label: 'Эта неделя' },
  { value: 'this_month', label: 'Этот месяц' },
  { value: 'this_year', label: 'Этот год' },
  { value: 'last_7_days', label: 'Последние 7 дней' },
  { value: 'last_30_days', label: 'Последние 30 дней' },
  { value: 'last_365_days', label: 'Последние 365 дней' },
  { value: 'all_time', label: 'Всё время' },
];

function todayISO(): string {
  const d = new Date();
  return d.toISOString().slice(0, 10);
}

export function PeriodSelect({ value, onChange }: PeriodSelectProps) {
  const [from, setFrom] = useState(value.from ?? '');
  const [to, setTo] = useState(value.to ?? '');

  useEffect(() => {
    setFrom(value.from ?? '');
    setTo(value.to ?? '');
  }, [value.from, value.to]);

  const isCustom = value.preset === null && (value.from !== null || value.to !== null);

  const handlePreset = (preset: PeriodPreset) => {
    onChange({ preset, from: null, to: null });
  };

  const selectedPreset: PeriodPreset | null = value.preset;

  const applyCustom = () => {
    if (!from && !to) return;
    onChange({ preset: null, from: from || null, to: to || null });
  };

  const fromLabel = useMemo(() => from || '—', [from]);
  const toLabel = useMemo(() => to || '—', [to]);

  return (
    <div className="flex flex-wrap items-center gap-2 text-sm">
      {PRESETS.map((p) => (
        <button
          key={p.value}
          type="button"
          onClick={() => handlePreset(p.value)}
          className={`rounded-full px-3 py-1.5 border transition ${
            selectedPreset === p.value
              ? 'border-blue-600 bg-blue-600 text-white'
              : 'border-slate-300 bg-white text-slate-700 hover:border-blue-500'
          }`}
        >
          {p.label}
        </button>
      ))}
      <span className="mx-1 text-slate-400">|</span>
      <input
        type="date"
        value={from}
        max={todayISO()}
        onChange={(e) => setFrom(e.target.value)}
        className="rounded border border-slate-300 px-2 py-1.5 text-slate-700"
      />
      <span className="text-slate-400">—</span>
      <input
        type="date"
        value={to}
        max={todayISO()}
        onChange={(e) => setTo(e.target.value)}
        className="rounded border border-slate-300 px-2 py-1.5 text-slate-700"
      />
      <button
        type="button"
        onClick={applyCustom}
        className={`rounded-full px-3 py-1.5 border transition ${
          isCustom
            ? 'border-blue-600 bg-blue-600 text-white'
            : 'border-slate-300 bg-white text-slate-700 hover:border-blue-500'
        }`}
      >
        Применить
      </button>
      {isCustom && (
        <span className="text-xs text-slate-500">
          {fromLabel} — {toLabel}
        </span>
      )}
    </div>
  );
}
