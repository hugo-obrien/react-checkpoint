import { useEffect, useState, type FormEvent } from 'react';
import { useCategoriesStore } from '../store/categoriesStore';
import { AsyncBoundary } from '../components/AsyncBoundary';
import { ErrorBox } from '../components/ErrorBox';
import { errorMessage } from '../types/async';
import type { Category } from '../types/api';

const PALETTE = ['#2563eb', '#16a34a', '#db2777', '#ea580c', '#7c3aed', '#0891b2', '#ca8a04'];

export function CategoriesPage() {
  const state = useCategoriesStore((s) => s.categories);
  const fetch = useCategoriesStore((s) => s.fetch);
  const add = useCategoriesStore((s) => s.add);
  const edit = useCategoriesStore((s) => s.edit);
  const remove = useCategoriesStore((s) => s.remove);
  const restore = useCategoriesStore((s) => s.restore);

  const [name, setName] = useState('');
  const [color, setColor] = useState(PALETTE[0]);
  const [localError, setLocalError] = useState<string | null>(null);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editName, setEditName] = useState('');
  const [editColor, setEditColor] = useState(PALETTE[0]);

  useEffect(() => {
    void fetch();
  }, [fetch]);

  const handleAdd = async (e: FormEvent) => {
    e.preventDefault();
    setLocalError(null);
    if (!name.trim()) {
      setLocalError('Введите название категории');
      return;
    }
    try {
      await add({ name: name.trim(), color });
      setName('');
    } catch (err) {
      setLocalError(errorMessage(err));
    }
  };

  const startEdit = (c: Category) => {
    setEditingId(c.id);
    setEditName(c.name);
    setEditColor(c.color);
  };

  const cancelEdit = () => {
    setEditingId(null);
    setEditName('');
    setEditColor(PALETTE[0]);
  };

  const handleEdit = async (c: Category) => {
    if (!editName.trim()) {
      setLocalError('Название категории не может быть пустым');
      return;
    }
    try {
      await edit(c.id, { name: editName.trim(), color: editColor });
      cancelEdit();
    } catch (err) {
      setLocalError(errorMessage(err));
    }
  };

  const handleRemove = async (c: Category) => {
    if (!window.confirm('Удалить категорию? Записи станут неактивными.')) return;
    try {
      await remove(c.id);
    } catch (err) {
      setLocalError(errorMessage(err));
    }
  };

  const handleRestore = async (c: Category) => {
    try {
      await restore(c.id);
    } catch (err) {
      setLocalError(errorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-slate-800">Категории</h1>

      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <h2 className="mb-3 text-lg font-semibold text-slate-800">Новая категория</h2>
        {localError ? <div className="mb-3"><ErrorBox message={localError} /></div> : null}
        <form onSubmit={handleAdd} className="flex flex-wrap items-end gap-3">
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700" htmlFor="catName">
              Название
            </label>
            <input
              id="catName"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-2"
            />
          </div>
          <div>
            <label className="mb-1 block text-sm font-medium text-slate-700" htmlFor="catColor">
              Цвет
            </label>
            <input
              id="catColor"
              type="color"
              value={color}
              onChange={(e) => setColor(e.target.value)}
              className="h-10 w-16 rounded-lg border border-slate-300"
            />
          </div>
          <button
            type="submit"
            className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            Добавить
          </button>
        </form>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <h2 className="mb-3 text-lg font-semibold text-slate-800">Список категорий</h2>
        <AsyncBoundary state={state}>
          {(data: Category[]) => {
            if (data.length === 0) {
              return <p className="py-6 text-center text-slate-400">Категорий пока нет.</p>;
            }
            return (
              <ul className="space-y-2">
                {data.map((c) => (
                  <li
                    key={c.id}
                    className={`flex items-center justify-between rounded-lg border p-3 ${
                      c.is_deleted ? 'border-slate-200 bg-slate-50 opacity-60' : 'border-slate-200'
                    }`}
                  >
                    <div className="flex items-center gap-3">
                      <span className="h-4 w-4 rounded-full" style={{ backgroundColor: editingId === c.id ? editColor : c.color }} />
                      {editingId === c.id ? (
                        <div className="flex flex-wrap items-center gap-2">
                          <input
                            type="text"
                            value={editName}
                            onChange={(e) => setEditName(e.target.value)}
                            className="rounded border border-slate-300 px-2 py-1 text-sm"
                            aria-label="Название категории"
                          />
                          <input
                            type="color"
                            value={editColor}
                            onChange={(e) => setEditColor(e.target.value)}
                            className="h-9 w-14 rounded border border-slate-300"
                            aria-label="Цвет категории"
                          />
                        </div>
                      ) : (
                        <span className={`font-medium ${c.is_deleted ? 'text-slate-500 line-through' : 'text-slate-800'}`}>
                          {c.name}
                        </span>
                      )}
                    </div>
                    <div className="flex items-center gap-2">
                      {editingId === c.id ? (
                        <>
                          <button
                            type="button"
                            onClick={() => void handleEdit(c)}
                            className="rounded bg-blue-600 px-3 py-1 text-xs font-medium text-white hover:bg-blue-700"
                          >
                            Сохранить
                          </button>
                          <button
                            type="button"
                            onClick={cancelEdit}
                            className="rounded bg-slate-100 px-3 py-1 text-xs text-slate-700 hover:bg-slate-200"
                          >
                            Отмена
                          </button>
                        </>
                      ) : !c.is_deleted ? (
                        <>
                          <button
                            type="button"
                            onClick={() => startEdit(c)}
                            className="rounded bg-slate-100 px-3 py-1 text-xs text-slate-700 hover:bg-slate-200"
                          >
                            Редактировать
                          </button>
                          <button
                            type="button"
                            onClick={() => void handleRemove(c)}
                            className="rounded bg-rose-100 px-3 py-1 text-xs text-rose-700 hover:bg-rose-200"
                          >
                            Удалить
                          </button>
                        </>
                      ) : (
                        <button
                          type="button"
                          onClick={() => void handleRestore(c)}
                          className="rounded bg-emerald-100 px-3 py-1 text-xs text-emerald-700 hover:bg-emerald-200"
                        >
                          Восстановить
                        </button>
                      )}
                    </div>
                  </li>
                ))}
              </ul>
            );
          }}
        </AsyncBoundary>
      </div>
    </div>
  );
}
