import { useEffect, useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useRecordsStore } from '../store/recordsStore';
import { useCategoriesStore } from '../store/categoriesStore';
import { ErrorBox } from '../components/ErrorBox';
import { errorMessage } from '../types/async';

export function RecordNewPage() {
  const navigate = useNavigate();
  const addRecord = useRecordsStore((s) => s.add);
  const categoriesState = useCategoriesStore((s) => s.categories);
  const fetchCategories = useCategoriesStore((s) => s.fetch);

  const [form, setForm] = useState({ date: '', category_id: '', balance: '', deposit: '', withdrawal: '' });
  const [localError, setLocalError] = useState<string | null>(null);

  useEffect(() => {
    void fetchCategories();
  }, [fetchCategories]);

  const categories = categoriesState.status === 'success' ? categoriesState.data : [];
  const activeCats = categories.filter((c) => !c.is_deleted);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setLocalError(null);
    const category_id = Number(form.category_id);
    if (!form.date || !category_id || form.balance === '') {
      setLocalError('Заполните дату, категорию и баланс');
      return;
    }
    try {
      await addRecord({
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

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-800">Новая запись</h1>
        <Link to="/records" className="text-sm font-medium text-blue-600 hover:underline">
          Назад
        </Link>
      </div>

      {localError ? <ErrorBox message={localError} /> : null}

      <form onSubmit={handleSubmit} className="space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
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
            <option value="">Выберите категорию…</option>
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
        <button
          type="submit"
          className="rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700"
        >
          Создать запись
        </button>
      </form>
    </div>
  );
}
