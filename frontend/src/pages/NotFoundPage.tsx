import { Link } from 'react-router-dom';

export function NotFoundPage() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-slate-100 px-4 text-center">
      <h1 className="text-6xl font-bold text-blue-700">404</h1>
      <p className="mt-2 text-lg text-slate-600">Страница не найдена</p>
      <Link to="/records" className="mt-6 rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700">
        Вернуться к записям
      </Link>
    </div>
  );
}
