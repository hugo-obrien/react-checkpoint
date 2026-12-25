import { useEffect } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { Layout } from './components/Layout';
import { PrivateRoute } from './components/PrivateRoute';
import { useAuthStore } from './store/authStore';
import { LoginPage } from './pages/LoginPage';
import { RegisterPage } from './pages/RegisterPage';
import { AdminLoginPage } from './pages/AdminLoginPage';
import { RecordsPage } from './pages/RecordsPage';
import { RecordNewPage } from './pages/RecordNewPage';
import { RecordEditPage } from './pages/RecordEditPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { SecuritiesPage } from './pages/SecuritiesPage';
import { CategoriesPage } from './pages/CategoriesPage';
import { ProfilePage } from './pages/ProfilePage';
import { AdminPage } from './pages/AdminPage';
import { NotFoundPage } from './pages/NotFoundPage';

/** Определяет текущую сессию при старте (для проверки прямого перехода). */
function SessionBootstrap() {
  const status = useAuthStore((s) => s.status);
  const fetchUser = useAuthStore((s) => s.fetchUser);
  const fetchAdmin = useAuthStore((s) => s.fetchAdmin);

  useEffect(() => {
    if (status !== 'idle') return;
    const path = window.location.pathname;
    // На страницах входа/регистрации сессию не проверяем
    if (path === '/login' || path === '/register' || path === '/admin/login') return;
    if (path.startsWith('/admin')) {
      void fetchAdmin();
    } else {
      void fetchUser();
    }
  }, [status, fetchUser, fetchAdmin]);

  return null;
}

export function App() {
  return (
    <BrowserRouter>
      <SessionBootstrap />
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/admin/login" element={<AdminLoginPage />} />

        <Route path="/" element={<Navigate to="/records" replace />} />

        <Route element={<PrivateRoute />}>
          <Route element={<Layout />}>
            <Route path="/records" element={<RecordsPage />} />
            <Route path="/records/new" element={<RecordNewPage />} />
            <Route path="/records/:id" element={<RecordEditPage />} />
            <Route path="/analytics" element={<AnalyticsPage />} />
            <Route path="/securities" element={<SecuritiesPage />} />
            <Route path="/categories" element={<CategoriesPage />} />
            <Route path="/profile" element={<ProfilePage />} />
          </Route>
        </Route>

        <Route element={<PrivateRoute adminOnly />}>
          <Route element={<Layout />}>
            <Route path="/admin" element={<AdminPage />} />
          </Route>
        </Route>

        <Route path="*" element={<NotFoundPage />} />
      </Routes>
    </BrowserRouter>
  );
}
