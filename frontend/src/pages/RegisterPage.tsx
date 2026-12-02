import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import { AuthFooterLink, AuthLayout } from '../components/AuthLayout';
import { ErrorBox } from '../components/ErrorBox';

export function RegisterPage() {
  const navigate = useNavigate();
  const registerUser = useAuthStore((s) => s.registerUser);
  const error = useAuthStore((s) => s.error);
  const status = useAuthStore((s) => s.status);
  const [login, setLogin] = useState('');
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [localError, setLocalError] = useState<string | null>(null);

  const submitting = status === 'loading';

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setLocalError(null);
    if (!login || !password) return;
    if (password.length < 6) {
      setLocalError('Пароль должен быть не короче 6 символов');
      return;
    }
    if (password !== confirm) {
      setLocalError('Пароли не совпадают');
      return;
    }
    const ok = await registerUser({ login, password });
    if (ok) navigate('/records');
  };

  return (
    <AuthLayout>
      <h2 className="mb-4 text-xl font-semibold text-slate-800">Регистрация</h2>
      {localError ? (
        <div className="mb-4"><ErrorBox message={localError} /></div>
      ) : error ? (
        <div className="mb-4"><ErrorBox message={error} /></div>
      ) : null}
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700" htmlFor="login">
            Логин
          </label>
          <input
            id="login"
            type="text"
            value={login}
            onChange={(e) => setLogin(e.target.value)}
            required
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-800 focus:border-blue-500 focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700" htmlFor="password">
            Пароль
          </label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-800 focus:border-blue-500 focus:outline-none"
          />
        </div>
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700" htmlFor="confirm">
            Подтверждение пароля
          </label>
          <input
            id="confirm"
            type="password"
            value={confirm}
            onChange={(e) => setConfirm(e.target.value)}
            required
            className="w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-800 focus:border-blue-500 focus:outline-none"
          />
        </div>
        <button
          type="submit"
          disabled={submitting || !login || !password || !confirm}
          className="w-full rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-50"
        >
          {submitting ? 'Создаём…' : 'Зарегистрироваться'}
        </button>
      </form>
      <AuthFooterLink to="/login">Уже есть аккаунт? Войти</AuthFooterLink>
    </AuthLayout>
  );
}
