import type { CategorySeries } from '../types/api';

/** Тип строки данных для recharts: дата + значения по имени серии */
export interface MergedDatum {
  date: string;
  [seriesName: string]: string | number;
}

/**
 * Склеить несколько серий точек в один массив, общий по датам.
 * Каждая серия становится колонкой по своему имени (name).
 * Даты сортируются по возрастанию.
 */
export function mergeSeries(series: CategorySeries[]): MergedDatum[] {
  const map = new Map<string, MergedDatum>();
  for (const s of series) {
    for (const point of s.points) {
      let row = map.get(point.date);
      if (!row) {
        row = { date: point.date };
        map.set(point.date, row);
      }
      row[s.name] = point.value;
    }
  }
  return Array.from(map.values()).sort((a, b) => a.date.localeCompare(b.date));
}

/** Форматирование числа в денежном виде (ru-RU). */
export function formatRuble(value: number): string {
  return value.toLocaleString('ru-RU');
}

