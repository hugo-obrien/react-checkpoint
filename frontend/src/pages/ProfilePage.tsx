import { useState, type FormEvent } from 'react';
import { useAuthStore } from '../store/authStore';
import { ErrorBox } from '../components/ErrorBox';
import { changePassword } from '../api/endpoints';
import { errorMessage } from '../types/async';

export function ProfilePage() {
  const user = useAuthStore((s) => s.user);
  const [oldPassword, setOldPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [localError, setLocalError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setLocalError(null);
    setMessage(null);
    if (newPassword.length < 6) {
      setLocalError('Новый пароль должен быть не короче 6 символов');
      return;
    }
    if (newPassword !== confirm) {
      setLocalError('Пароли не совпадают');
      return;
    }
    setSubmitting(true);
    try {
      await changePassword({ old_password: oldPassword, new_password: newPassword });
      setMessage('Пароль успешно изменён');
      setOldPassword('');
      setNewPassword('');
      setConfirm('');
    } catch (err) {
      setLocalError(errorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-xl space-y-6">
      <h1 className="text-2xl font-bold text-slate-800">Профиль</h1>

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <dl className="space-y-2 text-sm">
          <div className="flex justify-between">
            <dt className="text-slate-500">Логин</dt>
            <dd className="font-medium text-slate-800">{user?.login ?? '—'}</dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-slate-500">ID</dt>
            <dd className="font-medium text-slate-800">{user?.id ?? '—'}</dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-slate-500">Создан</dt>
            <dd className="font-medium text-slate-800">{user?.created_at ?? '—'}</dd>
          </div>
        </dl>
      </div>

      <form onSubmit={handleSubmit} className="space-y-4 rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <h2 className="text-lg font-semibold text-slate-800">Смена пароля</h2>
        {localError ? <ErrorBox message={localError} /> : null}
        {message ? (
          <div className="rounded-lg border border-emerald-300 bg-emerald-50 p-3 text-sm text-emerald-700">
            {message}
          </div>
        ) : null}
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700" htmlFor="oldPass">
            Старый пароль
          </label>
          <input
            id="oldPass"
            type="password"
            value={oldPassword}
            onChange={(e) => setOldPassword(e.target.value)}
            required
            className="w-full rounded-lg border border-slate-300 px-3 py-2"
          />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700" htmlFor="newPass">
            Новый пароль
          </label>
          <input
            id="newPass"
            type="password"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
            required
            className="w-full rounded-lg border border-slate-300 px-3 py-2"
          />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700" htmlFor="confirmPass">
            Подтверждение
          </label>
          <input
            id="confirmPass"
            type="password"
            value={confirm}
            onChange={(e) => setConfirm(e.target.value)}
            required
            className="w-full rounded-lg border border-slate-300 px-3 py-2"
          />
        </div>
        <button
          type="submit"
          disabled={submitting || !oldPassword || !newPassword || !confirm}
          className="rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-50"
        >
          {submitting ? 'Сохраняем…' : 'Сменить пароль'}
        </button>
      </form>
    </div>
  );
}
