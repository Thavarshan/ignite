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
    data: T | undefined;
    error: unknown;
    loading: boolean;
  }>({ data: undefined, error: undefined, loading: key !== null });

  useEffect(() => {
    loadRef.current = load;
  });

  useEffect(() => {
    if (key === null) {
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
        ...previous,
        error: undefined,
        loading: true,
      }));
      try {
        const data = await loadRef.current();
        if (isActive()) {
          setState({ data, error: undefined, loading: false });
        }
      } catch (error) {
        if (isActive()) {
          setState((previous) => ({ ...previous, error, loading: false }));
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

  return { ...state, reload };
}
