import type { ReactNode } from 'react';
import type { AsyncState } from '../types/async';
import { Spinner } from './Spinner';
import { ErrorBox } from './ErrorBox';

interface AsyncBoundaryProps<T> {
  state: AsyncState<T>;
  children: (data: T) => ReactNode;
}

/** Рендерит все три состояния AsyncState: loading / error / success */
export function AsyncBoundary<T>({ state, children }: AsyncBoundaryProps<T>) {
  if (state.status === 'loading') {
    return <Spinner label="Загрузка…" />;
  }
  if (state.status === 'error') {
    return <ErrorBox message={state.error} />;
  }
  return <>{children(state.data)}</>;
}
