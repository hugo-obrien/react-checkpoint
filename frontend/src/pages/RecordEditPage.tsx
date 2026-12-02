import { useEffect, useState, type FormEvent } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { useRecordsStore } from '../store/recordsStore';
import { useCategoriesStore } from '../store/categoriesStore';
import { ErrorBox } from '../components/ErrorBox';
import { Spinner } from '../components/Spinner';
import { errorMessage } from '../types/async';
import type { Record } from '../types/api';

export function RecordEditPage() {
  const { id } = useParams<{ id: string }>();
  const recordId = Number(id);
  const navigate = useNavigate();

  const records = useRecordsStore((s) => s.records);
  const fetchRecords = useRecordsStore((s) => s.fetch);
  const editRecord = useRecordsStore((s) => s.edit);
  const removeRecord = useRecordsStore((s) => s.remove);
  const categoriesState = useCategoriesStore((s) => s.categories);
  const fetchCategories = useCategoriesStore((s) => s.fetch);

  const [form, setForm] = useState<{
    date: string;
    category_id: string;
    balance: string;
    deposit: string;
    withdrawal: string;
  } | null>(null);
  const [localError, setLocalError] = useState<string | null>(null);

  useEffect(() => {
    void fetchCategories();
    if (!Number.isFinite(recordId)) {
      setLocalError('Неверный идентификатор записи');
      return;
    }
    void fetchRecords();
  }, [fetchCategories, fetchRecords, recordId]);

  // когда записи и категории загружены — заполняем форму
  useEffect(() => {
    if (records.status !== 'success' || form !== null) return;
    const rec = records.data.find((r) => r.id === recordId);
    if (!rec) {
      setLocalError('Запись не найдена');
      return;
    }
    setForm({
      date: rec.date,
      category_id: String(rec.category_id),
      balance: String(rec.balance),
      deposit: String(rec.deposit),
      withdrawal: String(rec.withdrawal),
    });
  }, [records, form, recordId]);

  const categories = categoriesState.status === 'success' ? categoriesState.data : [];
  const activeCats = categories.filter((c) => !c.is_deleted);

  if (records.status === 'loading') {
    return <Spinner label="Загрузка записи…" />;
  }
  if (records.status === 'error') {
    return <ErrorBox message={records.error} />;
  }

  const record: Record | undefined = records.data.find((r) => r.id === recordId);
  if (!record) {
    return <ErrorBox message="Запись не найдена" />;
  }

  if (!form) {
    return <Spinner label="Форма готова…" />;
  }

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    setLocalError(null);
    const category_id = Number(form.category_id);
    if (!form.date || !category_id || form.balance === '') {
      setLocalError('Заполните дату, категорию и баланс');
      return;
    }
    try {
      await editRecord(recordId, {
        date: form.date,
        category_id,
        balance: Number(form.balance),
        deposit: form.deposit === '' ? 0 : Number(form.deposit),
        withdrawal: form.withdrawal === '' ? 0 : Number(form.withdrawal),
      });
      navigate('/records');
    } catch (err) {
      setLocalError(errorMessage(err));
    }
  };

  const handleDelete = async () => {
    if (!window.confirm('Удалить эту запись?')) return;
    try {
      await removeRecord(recordId);
      navigate('/records');
    } catch (err) {
      setLocalError(errorMessage(err));
    }
  };

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-800">Редактирование записи</h1>
        <Link to="/records" className="text-sm font-medium text-blue-600 hover:underline">
          Назад
        </Link>
      </div>

      {localError ? <ErrorBox message={localError} /> : null}

      <form onSubmit={handleSave} className="space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700" htmlFor="date">
            Дата
          </label>
          <input
            id="date"
            type="date"
            value={form.date}
            onChange={(e) => setForm({ ...form, date: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2"
          />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700" htmlFor="category">
            Категория
          </label>
          <select
            id="category"
            value={form.category_id}
            onChange={(e) => setForm({ ...form, category_id: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2"
          >
            {activeCats.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700" htmlFor="balance">
            Баланс
          </label>
          <input
            id="balance"
            type="number"
            step="any"
            value={form.balance}
            onChange={(e) => setForm({ ...form, balance: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2"
          />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700" htmlFor="deposit">
            Пополнение
          </label>
          <input
            id="deposit"
            type="number"
            step="any"
            value={form.deposit}
            onChange={(e) => setForm({ ...form, deposit: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2"
          />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700" htmlFor="withdrawal">
            Вывод средств
          </label>
          <input
            id="withdrawal"
            type="number"
            step="any"
            value={form.withdrawal}
            onChange={(e) => setForm({ ...form, withdrawal: e.target.value })}
            className="w-full rounded-lg border border-slate-300 px-3 py-2"
          />
        </div>
        <div className="flex items-center gap-3">
          <button
            type="submit"
            className="rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700"
          >
            Сохранить
          </button>
          <button
            type="button"
            onClick={handleDelete}
            className="rounded-lg bg-rose-600 px-4 py-2 font-medium text-white hover:bg-rose-700"
          >
            Удалить
          </button>
        </div>
      </form>
    </div>
  );
}
