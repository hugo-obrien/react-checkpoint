import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import { AuthFooterLink, AuthLayout } from '../components/AuthLayout';
import { ErrorBox } from '../components/ErrorBox';

export function AdminLoginPage() {
  const navigate = useNavigate();
  const loginAdmin = useAuthStore((s) => s.loginAdmin);
  const error = useAuthStore((s) => s.error);
  const status = useAuthStore((s) => s.status);
  const [login, setLogin] = useState('');
  const [password, setPassword] = useState('');

  const submitting = status === 'loading';

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!login || !password) return;
    const ok = await loginAdmin({ login, password });
    if (ok) navigate('/admin');
  };

  return (
    <AuthLayout>
      <h2 className="mb-4 text-xl font-semibold text-slate-800">Вход для админа</h2>
      {error ? (
        <div className="mb-4"><ErrorBox message={error} /></div>
      ) : null}
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="mb-1 block text-sm font-medium text-slate-700" htmlFor="login">
            Логин админа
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
        <button
          type="submit"
          disabled={submitting || !login || !password}
          className="w-full rounded-lg bg-slate-800 px-4 py-2 font-medium text-white hover:bg-slate-900 disabled:opacity-50"
        >
          {submitting ? 'Входим…' : 'Войти как админ'}
        </button>
      </form>
      <AuthFooterLink to="/login">Вход для пользователя</AuthFooterLink>
    </AuthLayout>
  );
}
