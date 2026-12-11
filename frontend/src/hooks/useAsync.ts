import { useCallback, useEffect, useState } from 'react';

interface AsyncState<T> {
  data?: T;
  error?: string;
  loading: boolean;
}

export function useAsync<T>(fn: () => Promise<T>) {
  const [state, setState] = useState<AsyncState<T>>({ loading: true });

  const reload = useCallback(() => {
    setState({ loading: true });
    fn().then(
      (data) => setState({ data, loading: false }),
      (error: unknown) =>
        setState({
          error:
            error instanceof Error
              ? error.message
              : 'Не удалось загрузить данные.',
          loading: false,
        })
    );
  }, [fn]);

  useEffect(() => {
    reload();
  }, [reload]);

  return { ...state, reload };
}
