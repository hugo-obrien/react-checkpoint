import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { useRecordsStore } from '../store/recordsStore';
import { useCategoriesStore } from '../store/categoriesStore';
import { AsyncBoundary } from '../components/AsyncBoundary';
import { ErrorBox } from '../components/ErrorBox';
import { errorMessage } from '../types/async';
import type { Record } from '../types/api';

function formatNumber(n: number): string {
  return n.toLocaleString('ru-RU');
}

const CATEGORY_COLORS = ['#2563eb', '#16a34a', '#db2777', '#ea580c', '#7c3aed', '#0891b2'];
const PAGE_SIZES = [5, 10, 20, 100];

function categoryColor(index: number): string {
  return CATEGORY_COLORS[index % CATEGORY_COLORS.length];
}

export function RecordsPage() {
  const records = useRecordsStore((s) => s.records);
  const fetchRecords = useRecordsStore((s) => s.fetch);
  const addRecord = useRecordsStore((s) => s.add);
  const categories = useCategoriesStore((s) => s.categories);
  const fetchCategories = useCategoriesStore((s) => s.fetch);

  // фильтр по категории
  const [categoryFilter, setCategoryFilter] = useState<string>('all');
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [localError, setLocalError] = useState<string | null>(null);
  const [form, setForm] = useState({ date: '', category_id: '', balance: '', deposit: '', withdrawal: '' });
  const dateInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    void fetchCategories();
    void fetchRecords();
  }, [fetchCategories, fetchRecords]);

  const catList = categories.status === 'success' ? categories.data : [];
  const activeCats = catList.filter((c) => !c.is_deleted);

  // Фильтр + сортировка «новые → старые» по дате (и по id как вторичный ключ).
  const filteredRecords =
    records.status === 'success'
      ? records.data
          .filter((r) => (categoryFilter === 'all' ? true : String(r.category_id) === categoryFilter))
          .sort((a, b) => (a.date === b.date ? b.id - a.id : b.date.localeCompare(a.date)))
      : [];

  const totalPages = Math.max(1, Math.ceil(filteredRecords.length / pageSize));
  const safePage = Math.min(page, totalPages);
  const pageRecords = filteredRecords.slice((safePage - 1) * pageSize, safePage * pageSize);

  useEffect(() => {
    if (page > totalPages) setPage(totalPages);
  }, [page, totalPages]);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    setLocalError(null);
    const category_id = Number(form.category_id);
    if (!form.date || !category_id || form.balance === '') {
      setLocalError('Заполните дату, категорию и баланс');
      return;
    }
    const balance = Number(form.balance);
    const deposit = form.deposit === '' ? 0 : Number(form.deposit);
    const withdrawal = form.withdrawal === '' ? 0 : Number(form.withdrawal);
    try {
      await addRecord({ date: form.date, category_id, balance, deposit, withdrawal });
      setForm({ date: '', category_id: '', balance: '', deposit: '', withdrawal: '' });
      dateInputRef.current?.focus();
      void fetchRecords();
    } catch (err) {
      setLocalError(errorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-800">Записи накоплений</h1>
        <Link
          to="/records/new"
          className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
        >
          + Новая запись
        </Link>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <h2 className="mb-3 text-lg font-semibold text-slate-800">Быстрое добавление</h2>
        {localError ? <div className="mb-3"><ErrorBox message={localError} /></div> : null}
        <form onSubmit={handleCreate} className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <input
            ref={dateInputRef}
            type="date"
            value={form.date}
            onChange={(e) => setForm({ ...form, date: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            aria-label="Дата"
          />
          <select
            value={form.category_id}
            onChange={(e) => setForm({ ...form, category_id: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            aria-label="Категория"
          >
            <option value="">Категория…</option>
            {activeCats.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
          <input
            type="number"
            step="any"
            value={form.balance}
            onChange={(e) => setForm({ ...form, balance: e.target.value })}
            placeholder="Баланс"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="number"
            step="any"
            value={form.deposit}
            onChange={(e) => setForm({ ...form, deposit: e.target.value })}
            placeholder="Пополнение"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <input
            type="number"
            step="any"
            value={form.withdrawal}
            onChange={(e) => setForm({ ...form, withdrawal: e.target.value })}
            placeholder="Вывод средств"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <button
            type="submit"
            className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            Добавить
          </button>
        </form>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <h2 className="mb-3 text-lg font-semibold text-slate-800">Список записей</h2>
        <div className="mb-3 flex flex-wrap items-center gap-2">
          <label className="text-sm text-slate-500">Категория:</label>
          <select
            value={categoryFilter}
            onChange={(e) => {
              setCategoryFilter(e.target.value);
              setPage(1);
            }}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
          >
            <option value="all">Все</option>
            {activeCats.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </div>

        <AsyncBoundary state={records}>
          {(data: Record[]) => {
            if (data.length === 0) {
              return <p className="py-6 text-center text-slate-400">Записей пока нет. Добавьте первую.</p>;
            }
            return (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                  <thead className="text-slate-500">
                    <tr>
                      <th className="py-2 pr-4">Дата</th>
                      <th className="py-2 pr-4">Категория</th>
                      <th className="py-2 pr-4 text-right">Баланс</th>
                      <th className="py-2 pr-4 text-right">Пополнение</th>
                      <th className="py-2 pr-4 text-right">Вывод средств</th>
                      <th className="py-2" />
                    </tr>
                  </thead>
                  <tbody>
                    {pageRecords.map((r, i) => {
                      const cat = catList.find((c) => c.id === r.category_id);
                      const color = cat?.color ?? categoryColor(i);
                      return (
                        <tr key={r.id} className="border-t border-slate-100">
                          <td className="py-2 pr-4 text-slate-700">{r.date}</td>
                          <td className="py-2 pr-4">
                            <span className="inline-flex items-center gap-2">
                              <span className="h-3 w-3 rounded-full" style={{ backgroundColor: color }} />
                              {cat?.name ?? `#${r.category_id}`}
                            </span>
                          </td>
                          <td className="py-2 pr-4 text-right font-medium text-slate-800">{formatNumber(r.balance)}</td>
                          <td className="py-2 pr-4 text-right text-emerald-600">{formatNumber(r.deposit)}</td>
                          <td className="py-2 pr-4 text-right text-rose-600">{formatNumber(r.withdrawal)}</td>
                          <td className="py-2 pr-4 text-right">
                            <Link to={`/records/${r.id}`} className="font-medium text-blue-600 hover:underline">
                              Редактировать
                            </Link>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {filteredRecords.length > 0 ? (
                <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2">
                    <label className="text-sm text-slate-500" htmlFor="pageSize">
                      Записей на странице:
                    </label>
                    <select
                      id="pageSize"
                      value={pageSize}
                      onChange={(e) => {
                        setPageSize(Number(e.target.value));
                        setPage(1);
                      }}
                      className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
                    >
                      {PAGE_SIZES.map((size) => (
                        <option key={size} value={size}>
                          {size}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setPage((p) => Math.max(1, p - 1))}
                      disabled={safePage <= 1}
                      className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm text-slate-600 disabled:opacity-40"
                    >
                      ← Назад
                    </button>
                    <span className="text-sm text-slate-500">
                      {safePage} / {totalPages}
                    </span>
                    <button
                      type="button"
                      onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                      disabled={safePage >= totalPages}
                      className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm text-slate-600 disabled:opacity-40"
                    >
                      Вперёд →
                    </button>
                  </div>
                </div>
              ) : null}
              </>
            );
          }}
        </AsyncBoundary>
      </div>
    </div>
  );
}

