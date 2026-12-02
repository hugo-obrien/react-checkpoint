import { useEffect, useState } from 'react';
import { adminListUsers, adminSetPassword } from '../api/endpoints';
import { AsyncBoundary } from '../components/AsyncBoundary';
import { ErrorBox } from '../components/ErrorBox';
import { asError, asSuccess, errorMessage, initialLoading, type AsyncState } from '../types/async';
import type { User } from '../types/api';

export function AdminPage() {
  const [users, setUsers] = useState<AsyncState<User[]>>(initialLoading());
  const [modal, setModal] = useState<{ user: User } | null>(null);
  const [newPassword, setNewPassword] = useState('');
  const [modalError, setModalError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const load = async () => {
    setUsers(initialLoading());
    try {
      const data = await adminListUsers();
      setUsers(asSuccess(data));
    } catch (err) {
      setUsers(asError(errorMessage(err)));
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const openSet = (user: User) => {
    setModal({ user });
    setNewPassword('');
    setModalError(null);
  };

  const handleSetPassword = async () => {
    if (!modal) return;
    if (newPassword.length < 6) {
      setModalError('Пароль должен быть не короче 6 символов');
      return;
    }
    setSaving(true);
    setModalError(null);
    try {
      await adminSetPassword(modal.user.id, { new_password: newPassword });
      setModal(null);
      setNewPassword('');
    } catch (err) {
      setModalError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-slate-800">Админ-панель</h1>
        <button
          type="button"
          onClick={() => void load()}
          className="rounded-lg border border-slate-300 px-4 py-2 text-sm text-slate-700 hover:bg-slate-50"
        >
          Обновить
        </button>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
        <h2 className="mb-3 text-lg font-semibold text-slate-800">Пользователи</h2>
        <AsyncBoundary state={users}>
          {(data: User[]) => {
            if (data.length === 0) {
              return <p className="py-6 text-center text-slate-400">Пользователей пока нет.</p>;
            }
            return (
              <table className="w-full text-left text-sm">
                <thead className="text-slate-500">
                  <tr>
                    <th className="py-2 pr-4">Логин</th>
                    <th className="py-2 pr-4">ID</th>
                    <th className="py-2 pr-4">Создан</th>
                    <th className="py-2" />
                  </tr>
                </thead>
                <tbody>
                  {data.map((u) => (
                    <tr key={u.id} className="border-t border-slate-100">
                      <td className="py-2 pr-4 font-medium text-slate-800">{u.login}</td>
                      <td className="py-2 pr-4 text-slate-500">{u.id}</td>
                      <td className="py-2 pr-4 text-slate-500">{u.created_at}</td>
                      <td className="py-2 text-right">
                        <button
                          type="button"
                          onClick={() => openSet(u)}
                          className="rounded-lg bg-blue-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-blue-700"
                        >
                          Задать пароль
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            );
          }}
        </AsyncBoundary>
      </div>

      {modal ? (
        <div className="fixed inset-0 flex items-center justify-center bg-slate-900/40 p-4">
          <div className="w-full max-w-md rounded-xl bg-white p-6 shadow-lg">
            <h3 className="mb-4 text-lg font-semibold text-slate-800">
              Задать пароль: {modal.user.login}
            </h3>
            {modalError ? <div className="mb-3"><ErrorBox message={modalError} /></div> : null}
            <label className="mb-1 block text-sm font-medium text-slate-700" htmlFor="newPass">
              Новый пароль
            </label>
            <input
              id="newPass"
              type="password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2"
            />
            <div className="mt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setModal(null)}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm text-slate-700 hover:bg-slate-50"
              >
                Отмена
              </button>
              <button
                type="button"
                onClick={() => void handleSetPassword()}
                disabled={saving}
                className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
              >
                {saving ? 'Сохраняем…' : 'Сохранить'}
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
