import { useState, type FormEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import { AuthFooterLink, AuthLayout } from '../components/AuthLayout';
import { ErrorBox } from '../components/ErrorBox';

export function LoginPage() {
  const navigate = useNavigate();
  const loginUser = useAuthStore((s) => s.loginUser);
  const error = useAuthStore((s) => s.error);
  const status = useAuthStore((s) => s.status);
  const [login, setLogin] = useState('');
  const [password, setPassword] = useState('');

  const submitting = status === 'loading';

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!login || !password) return;
    const ok = await loginUser({ login, password });
    if (ok) navigate('/records');
  };

  return (
    <AuthLayout>
      <h2 className="mb-4 text-xl font-semibold text-slate-800">Вход</h2>
      {error ? <div className="mb-4"><ErrorBox message={error} /></div> : null}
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
        <button
          type="submit"
          disabled={submitting || !login || !password}
          className="w-full rounded-lg bg-blue-600 px-4 py-2 font-medium text-white hover:bg-blue-700 disabled:opacity-50"
        >
          {submitting ? 'Входим…' : 'Войти'}
        </button>
      </form>
      <AuthFooterLink to="/register">Нет аккаунта? Зарегистрируйтесь</AuthFooterLink>
      <AuthFooterLink to="/admin/login">Вход для админа</AuthFooterLink>
    </AuthLayout>
  );
}
