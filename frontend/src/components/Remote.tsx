import type { ReactNode } from 'react';
import { useAsync } from '../hooks/useAsync';

export function Remote<T>({
  load,
  children,
}: {
  load: () => Promise<T>;
  children: (data: T) => ReactNode;
}) {
  const { data, error, loading, reload } = useAsync(load);
  if (loading)
    return (
      <p className="card animate-pulse" role="status">
        Загрузка…
      </p>
    );
  if (error)
    return (
      <div className="card" role="alert">
        <p className="text-rose-600">{error}</p>
        <button className="btn mt-3" onClick={reload}>
          Повторить
        </button>
      </div>
    );
  return <>{children(data as T)}</>;
}
