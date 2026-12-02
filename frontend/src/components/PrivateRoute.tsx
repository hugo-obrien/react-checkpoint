import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuthStore } from '../store/authStore';
import { Spinner } from './Spinner';

interface PrivateRouteProps {
  /** mark admin routes that require admin session */
  adminOnly?: boolean;
}

export function PrivateRoute({ adminOnly = false }: PrivateRouteProps) {
  const status = useAuthStore((s) => s.status);
  const user = useAuthStore((s) => s.user);
  const admin = useAuthStore((s) => s.admin);
  const location = useLocation();

  // Пока определяем сессию — показываем спиннер
  if (status === 'idle' || status === 'loading') {
    return <Spinner label="Проверка доступа…" />;
  }

  if (adminOnly) {
    if (admin) return <Outlet />;
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  if (user) return <Outlet />;
  return <Navigate to="/login" state={{ from: location }} replace />;
}
