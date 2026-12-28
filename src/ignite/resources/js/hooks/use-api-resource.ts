import { useCallback, useEffect, useRef, useState } from "react";

export interface ApiResource<T> {
  data: T | undefined;
  error: unknown;
  loading: boolean;
  reload: () => void;
}

/**
 * Load data whenever `key` changes. Pass `null` to skip loading. `load` always
 * sees the latest props, so the key only needs to describe what changes.
 */
export function useApiResource<T>(
  key: string | null,
  load: () => Promise<T>,
): ApiResource<T> {
  const loadRef = useRef(load);
  const [version, setVersion] = useState(0);
  const [state, setState] = useState<{
    key: string | null;
    data: T | undefined;
    error: unknown;
    loading: boolean;
  }>({ key, data: undefined, error: undefined, loading: key !== null });

  useEffect(() => {
    loadRef.current = load;
  });

  useEffect(() => {
    if (key === null) {
      setState({
        key: null,
        data: undefined,
        error: undefined,
        loading: false,
      });
      return;
    }
    let active = true;
    const isActive = () => active;

    async function run() {
      await Promise.resolve();
      if (!isActive()) {
        return;
      }
      setState((previous) => ({
        key,
        data: previous.key === key ? previous.data : undefined,
        error: undefined,
        loading: true,
      }));
      try {
        const data = await loadRef.current();
        if (isActive()) {
          setState({ key, data, error: undefined, loading: false });
        }
      } catch (error) {
        if (isActive()) {
          setState((previous) => ({
            key,
            data: previous.key === key ? previous.data : undefined,
            error,
            loading: false,
          }));
        }
      }
    }

    void run();
    return () => {
      active = false;
    };
  }, [key, version]);

  const reload = useCallback(() => {
    setVersion((value) => value + 1);
  }, []);

  const visibleState =
    state.key === key
      ? state
      : { data: undefined, error: undefined, loading: key !== null };

  return {
    data: visibleState.data,
    error: visibleState.error,
    loading: visibleState.loading,
    reload,
  };
}
