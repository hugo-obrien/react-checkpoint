import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from 'react';
import { exportSecurityRecordsCsv, importSecurityRecordsCsv } from '../api/endpoints';
import { useSecuritiesStore } from '../store/securitiesStore';
import { AsyncBoundary } from '../components/AsyncBoundary';
import { ErrorBox } from '../components/ErrorBox';
import { PeriodSelect } from '../components/PeriodSelect';
import { SeriesChart } from '../components/SeriesChart';
import { errorMessage } from '../types/async';
import type {
  CategorySeries,
  SecuritiesAnalyticsResponse,
  SecurityRecord,
  SecurityType,
} from '../types/api';

const PAGE_SIZES = [5, 10, 20, 50, 100];

function todayISO(): string {
  const d = new Date();
  const offset = d.getTimezoneOffset() * 60000;
  return new Date(d.getTime() - offset).toISOString().slice(0, 10);
}

function formatNumber(n: number): string {
  return n.toLocaleString('ru-RU', { maximumFractionDigits: 4 });
}

function analyticsSeries(data: SecuritiesAnalyticsResponse): { perSecurity: CategorySeries[]; total: CategorySeries[] } {
  const perSecurity: CategorySeries[] = data.by_security.map((s) => ({
    category_id: s.security_id,
    name: s.name,
    color: s.color,
    points: s.points,
  }));
  const total: CategorySeries[] = [
    { category_id: -1, name: 'Всего по портфелю', color: '#0f172a', points: data.total },
  ];
  return { perSecurity, total };
}

export function SecuritiesPage() {
  const records = useSecuritiesStore((s) => s.records);
  const types = useSecuritiesStore((s) => s.types);
  const analytics = useSecuritiesStore((s) => s.analytics);
  const period = useSecuritiesStore((s) => s.period);
  const setPeriod = useSecuritiesStore((s) => s.setPeriod);
  const fetchRecords = useSecuritiesStore((s) => s.fetchRecords);
  const fetchTypes = useSecuritiesStore((s) => s.fetchTypes);
  const fetchAnalytics = useSecuritiesStore((s) => s.fetchAnalytics);
  const add = useSecuritiesStore((s) => s.add);
  const editRecord = useSecuritiesStore((s) => s.edit);

  const [form, setForm] = useState({
    date: todayISO(),
    securityName: '',
    quantity: '',
    price: '',
  });
  const [securityFilter, setSecurityFilter] = useState('all');
  const [page, setPage] = useState(1);
  const [pageSize, setPageSize] = useState(10);
  const [localError, setLocalError] = useState<string | null>(null);
  const [editError, setEditError] = useState<string | null>(null);
  const [importStatus, setImportStatus] = useState<{ ok: boolean; text: string } | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editForm, setEditForm] = useState({
    date: '',
    securityName: '',
    quantity: '',
    price: '',
  });
  const dateInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    void fetchRecords();
    void fetchTypes();
  }, [fetchRecords, fetchTypes]);

  useEffect(() => {
    void fetchAnalytics(period);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [period.preset, period.from, period.to]);

  const typeList = types.status === 'success' ? types.data : [];

  const filteredRecords =
    records.status === 'success'
      ? [...records.data]
          .filter((r) => (securityFilter === 'all' ? true : String(r.security_id) === securityFilter))
          .sort((a, b) =>
            a.date === b.date ? b.id - a.id : b.date.localeCompare(a.date),
          )
      : [];

  const totalPages = Math.max(1, Math.ceil(filteredRecords.length / pageSize));
  const safePage = Math.min(page, totalPages);
  const pageRecords = filteredRecords.slice((safePage - 1) * pageSize, safePage * pageSize);

  useEffect(() => {
    if (page > totalPages) setPage(totalPages);
  }, [page, totalPages]);

  const handleAdd = async (e: FormEvent) => {
    e.preventDefault();
    setLocalError(null);
    const securityName = form.securityName.trim();
    const quantity = Number(form.quantity);
    const price = Number(form.price);
    if (!form.date || !securityName || form.quantity === '' || form.price === '') {
      setLocalError('Заполните дату, вид ценной бумаги, количество и стоимость');
      return;
    }
    if (!Number.isFinite(quantity) || quantity < 0 || !Number.isFinite(price) || price < 0) {
      setLocalError('Количество и стоимость должны быть неотрицательными числами');
      return;
    }
    try {
      await add({ date: form.date, security_name: securityName, quantity, price });
      setForm({ date: todayISO(), securityName: '', quantity: '', price: '' });
      dateInputRef.current?.focus();
      void fetchTypes();
      void fetchRecords();
      void fetchAnalytics(period);
    } catch (err) {
      setLocalError(errorMessage(err));
    }
  };

  const startEdit = (r: SecurityRecord) => {
    setEditingId(r.id);
    setEditError(null);
    setEditForm({
      date: r.date,
      securityName: r.security_name,
      quantity: String(r.quantity),
      price: String(r.price),
    });
  };

  const cancelEdit = () => {
    setEditingId(null);
    setEditError(null);
    setEditForm({ date: '', securityName: '', quantity: '', price: '' });
  };

  const handleExport = async () => {
    setImportStatus(null);
    try {
      const blob = await exportSecurityRecordsCsv();
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'securities.csv';
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setImportStatus({ ok: false, text: errorMessage(err) });
    }
  };

  const handleImport = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = '';
    if (!file) return;
    setImportStatus(null);
    try {
      const result = await importSecurityRecordsCsv(file);
      setImportStatus({
        ok: true,
        text: `Импорт завершён: создано ${result.created}, обновлено ${result.updated}`,
      });
      setPage(1);
      void fetchTypes();
      void fetchRecords();
      void fetchAnalytics(period);
    } catch (err) {
      setImportStatus({ ok: false, text: errorMessage(err) });
    }
  };

  const handleEdit = async (r: SecurityRecord) => {
    setEditError(null);
    const securityName = editForm.securityName.trim();
    const quantity = Number(editForm.quantity);
    const price = Number(editForm.price);
    if (!editForm.date || !securityName || editForm.quantity === '' || editForm.price === '') {
      setEditError('Заполните дату, вид ценной бумаги, количество и стоимость');
      return;
    }
    if (!Number.isFinite(quantity) || quantity < 0 || !Number.isFinite(price) || price < 0) {
      setEditError('Количество и стоимость должны быть неотрицательными числами');
      return;
    }
    try {
      await editRecord(r.id, {
        date: editForm.date,
        security_name: securityName,
        quantity,
        price,
      });
      cancelEdit();
      void fetchTypes();
      void fetchAnalytics(period);
    } catch (err) {
      setEditError(errorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-slate-800">Учёт акций и ценных бумаг</h1>

      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <p className="mb-2 text-sm font-medium text-slate-600">Период отображения графиков</p>
        <PeriodSelect value={period} onChange={setPeriod} />
      </div>

      <AsyncBoundary state={analytics}>
        {(data: SecuritiesAnalyticsResponse) => {
          if (data.total.length === 0 && data.by_security.length === 0) {
            return (
              <p className="rounded-xl border border-slate-200 bg-white py-10 text-center text-slate-400 shadow-sm">
                Нет данных за выбранный период.
              </p>
            );
          }
          const { perSecurity, total } = analyticsSeries(data);
          return (
            <SeriesChart
              title="Стоимость ценных бумаг по видам"
              description="Стоимость каждой бумаги и общая стоимость портфеля"
              series={[...perSecurity, ...total]}
            />
          );
        }}
      </AsyncBoundary>

      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <h2 className="mb-3 text-lg font-semibold text-slate-800">Добавить запись</h2>
        {localError ? (
          <div className="mb-3">
            <ErrorBox message={localError} />
          </div>
        ) : null}
        <form onSubmit={handleAdd} className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-6">
          <input
            ref={dateInputRef}
            type="date"
            value={form.date}
            onChange={(e) => setForm({ ...form, date: e.target.value })}
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            aria-label="Дата"
          />
          <input
            type="text"
            list="security-types"
            value={form.securityName}
            onChange={(e) => setForm({ ...form, securityName: e.target.value })}
            placeholder="Вид ценной бумаги"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            aria-label="Вид ценной бумаги"
          />
          <datalist id="security-types">
            {typeList.map((t: SecurityType) => (
              <option key={t.id} value={t.name} />
            ))}
          </datalist>
          <input
            type="number"
            step="any"
            min="0"
            value={form.quantity}
            onChange={(e) => setForm({ ...form, quantity: e.target.value })}
            placeholder="Количество"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            aria-label="Количество"
          />
          <input
            type="number"
            step="any"
            min="0"
            value={form.price}
            onChange={(e) => setForm({ ...form, price: e.target.value })}
            placeholder="Стоимость за единицу"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
            aria-label="Стоимость"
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
        <h2 className="mb-3 text-lg font-semibold text-slate-800">Список учёта ценных бумаг</h2>
        {editError ? (
          <div className="mb-3">
            <ErrorBox message={editError} />
          </div>
        ) : null}
        {importStatus ? (
          importStatus.ok ? (
            <div className="mb-3 rounded-lg border border-emerald-300 bg-emerald-50 p-4 text-sm text-emerald-700">
              {importStatus.text}
            </div>
          ) : (
            <div className="mb-3">
              <ErrorBox message={importStatus.text} />
            </div>
          )
        ) : null}
        <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2">
            <label className="text-sm text-slate-500" htmlFor="securityFilter">
              Ценная бумага:
            </label>
            <select
              id="securityFilter"
              value={securityFilter}
              onChange={(e) => {
                setSecurityFilter(e.target.value);
                setPage(1);
              }}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            >
              <option value="all">Все</option>
              {typeList.map((t: SecurityType) => (
                <option key={t.id} value={t.id}>
                  {t.name}
                </option>
              ))}
            </select>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => void handleExport()}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50"
            >
              Экспорт CSV
            </button>
            <label
              htmlFor="importCsv"
              className="cursor-pointer rounded-lg border border-slate-300 px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50"
            >
              Импорт CSV
            </label>
            <input
              id="importCsv"
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => void handleImport(e)}
              className="hidden"
            />
          </div>
        </div>
        <AsyncBoundary state={records}>
          {(data: SecurityRecord[]) => {
            if (data.length === 0) {
              return <p className="py-6 text-center text-slate-400">Записей пока нет. Добавьте первую.</p>;
            }
            if (filteredRecords.length === 0) {
              return <p className="py-6 text-center text-slate-400">Записей по выбранной бумаге нет.</p>;
            }
            return (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-sm">
                    <thead className="text-slate-500">
                      <tr>
                        <th className="py-2 pr-4">Дата</th>
                        <th className="py-2 pr-4">Вид ценной бумаги</th>
                        <th className="py-2 pr-4 text-right">Текущее количество</th>
                        <th className="py-2 pr-4 text-right">Стоимость</th>
                        <th className="py-2 text-right">Действия</th>
                      </tr>
                    </thead>
                    <tbody>
                      {pageRecords.map((r) =>
                        editingId === r.id ? (
                          <tr key={r.id} className="border-t border-slate-100 bg-slate-50">
                            <td className="py-2 pr-4">
                              <input
                                type="date"
                                value={editForm.date}
                                onChange={(e) => setEditForm({ ...editForm, date: e.target.value })}
                                className="rounded border border-slate-300 px-2 py-1 text-sm"
                                aria-label="Дата"
                              />
                            </td>
                            <td className="py-2 pr-4">
                              <input
                                type="text"
                                list="security-types"
                                value={editForm.securityName}
                                onChange={(e) =>
                                  setEditForm({ ...editForm, securityName: e.target.value })
                                }
                                className="w-full rounded border border-slate-300 px-2 py-1 text-sm"
                                aria-label="Вид ценной бумаги"
                              />
                            </td>
                            <td className="py-2 pr-4 text-right">
                              <input
                                type="number"
                                step="any"
                                min="0"
                                value={editForm.quantity}
                                onChange={(e) =>
                                  setEditForm({ ...editForm, quantity: e.target.value })
                                }
                                className="w-24 rounded border border-slate-300 px-2 py-1 text-right text-sm"
                                aria-label="Количество"
                              />
                            </td>
                            <td className="py-2 pr-4 text-right">
                              <input
                                type="number"
                                step="any"
                                min="0"
                                value={editForm.price}
                                onChange={(e) => setEditForm({ ...editForm, price: e.target.value })}
                                className="w-28 rounded border border-slate-300 px-2 py-1 text-right text-sm"
                                aria-label="Стоимость"
                              />
                            </td>
                            <td className="py-2 text-right">
                              <div className="flex justify-end gap-2">
                                <button
                                  type="button"
                                  onClick={() => void handleEdit(r)}
                                  className="rounded bg-blue-600 px-3 py-1 text-xs font-medium text-white hover:bg-blue-700"
                                >
                                  Сохранить
                                </button>
                                <button
                                  type="button"
                                  onClick={cancelEdit}
                                  className="rounded bg-slate-200 px-3 py-1 text-xs font-medium text-slate-700 hover:bg-slate-300"
                                >
                                  Отмена
                                </button>
                              </div>
                            </td>
                          </tr>
                        ) : (
                          <tr key={r.id} className="border-t border-slate-100">
                            <td className="py-2 pr-4 text-slate-700">{r.date}</td>
                            <td className="py-2 pr-4 text-slate-800">{r.security_name}</td>
                            <td className="py-2 pr-4 text-right font-medium text-slate-800">
                              {formatNumber(r.quantity)}
                            </td>
                            <td className="py-2 pr-4 text-right font-medium text-slate-800">
                              {formatNumber(r.price)}
                            </td>
                            <td className="py-2 text-right">
                              <button
                                type="button"
                                onClick={() => startEdit(r)}
                                className="rounded bg-slate-100 px-3 py-1 text-xs text-slate-700 hover:bg-slate-200"
                              >
                                Редактировать
                              </button>
                            </td>
                          </tr>
                        ),
                      )}
                    </tbody>
                  </table>
                </div>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2">
                    <label className="text-sm text-slate-500" htmlFor="securitiesPageSize">
                      Записей на странице:
                    </label>
                    <select
                      id="securitiesPageSize"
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
              </>
            );
          }}
        </AsyncBoundary>
      </div>
    </div>
  );
}
