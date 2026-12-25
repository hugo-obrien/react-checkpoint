import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
  `rounded-lg px-3 py-2 text-sm font-medium transition ${
    isActive ? 'bg-blue-600 text-white' : 'text-slate-600 hover:bg-slate-100'
  }`;

export function Layout() {
  const user = useAuthStore((s) => s.user);
  const admin = useAuthStore((s) => s.admin);
  const logout = useAuthStore((s) => s.logout);
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-slate-100">
      <header className="bg-white border-b border-slate-200">
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3">
          <Link to="/records" className="text-xl font-bold text-blue-700">
            💰 Учёт накоплений
          </Link>
          <nav className="flex items-center gap-1">
            {user ? (
              <>
                <NavLink to="/records" className={navLinkClass} end>
                  Записи
                </NavLink>
                <NavLink to="/categories" className={navLinkClass}>
                  Категории
                </NavLink>
                <NavLink to="/analytics" className={navLinkClass}>
                  Аналитика
                </NavLink>
                <NavLink to="/securities" className={navLinkClass}>
                  Ценные бумаги
                </NavLink>
                <NavLink to="/profile" className={navLinkClass}>
                  Профиль
                </NavLink>
              </>
            ) : null}
            {admin ? (
              <>
                <NavLink to="/admin" className={navLinkClass}>
                  Админ-панель
                </NavLink>
              </>
            ) : null}
          </nav>
          <div className="flex items-center gap-3">
            {admin && <span className="text-sm text-slate-500">Админ: {admin.login}</span>}
            {user && <span className="text-sm text-slate-500">{user.login}</span>}
            <button
              type="button"
              onClick={handleLogout}
              className="rounded-lg bg-slate-200 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-300"
            >
              Выйти
            </button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-6xl px-4 py-6">
        <Outlet />
      </main>
    </div>
  );
}
