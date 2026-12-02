import { Link } from 'react-router-dom';
import type { ReactNode } from 'react';

export function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-100 px-4">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-sm">
        <h1 className="mb-1 text-2xl font-bold text-blue-700">💰 Учёт накоплений</h1>
        <p className="mb-6 text-sm text-slate-500">Личный сервис учёта накоплений</p>
        {children}
      </div>
    </div>
  );
}

export function AuthFooterLink({ to, children }: { to: string; children: ReactNode }) {
  return (
    <p className="mt-6 text-center text-sm text-slate-500">
      <Link to={to} className="font-medium text-blue-600 hover:underline">
        {children}
      </Link>
    </p>
  );
}
