import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";
import {
  RouterContext,
  formatUrl,
  queryFromSearch,
  useOptionalRouter,
  type AppRouter,
  type RouteResolver,
  type RouterUrl,
} from "@/lib/router-context";

function defaultResolve(pathname: string) {
  return { pathname, query: {} };
}

interface RouterProviderProps {
  children: ReactNode;
  resolve?: RouteResolver;
}

/**
 * Browser history-backed router provider. It listens to popstate so back and
 * forward navigation updates the page, and maps the current pathname to its
 * route pattern and query values.
 */
export function RouterProvider({
  children,
  resolve = defaultResolve,
}: RouterProviderProps) {
  const [location, setLocation] = useState(() => ({
    pathname: window.location.pathname,
    search: window.location.search,
  }));

  useEffect(() => {
    function onPopState() {
      setLocation({
        pathname: window.location.pathname,
        search: window.location.search,
      });
    }
    window.addEventListener("popstate", onPopState);
    return () => {
      window.removeEventListener("popstate", onPopState);
    };
  }, []);

  const navigate = useCallback(
    (url: RouterUrl, replace: boolean): Promise<boolean> => {
      const next = formatUrl(url);
      const current = `${window.location.pathname}${window.location.search}`;
      if (next !== current) {
        if (replace) {
          window.history.replaceState(null, "", next);
        } else {
          window.history.pushState(null, "", next);
        }
        setLocation({
          pathname: window.location.pathname,
          search: window.location.search,
        });
      }
      return Promise.resolve(true);
    },
    [],
  );

  const push = useCallback(
    (url: RouterUrl) => navigate(url, false),
    [navigate],
  );
  const replace = useCallback(
    (url: RouterUrl) => navigate(url, true),
    [navigate],
  );

  const value = useMemo<AppRouter>(() => {
    const matched = resolve(location.pathname);
    return {
      pathname: matched.pathname,
      asPath: `${location.pathname}${location.search}`,
      isReady: true,
      query: { ...matched.query, ...queryFromSearch(location.search) },
      push,
      replace,
    };
  }, [location, push, replace, resolve]);

  return (
    <RouterContext.Provider value={value}>{children}</RouterContext.Provider>
  );
}

/**
 * Return the active router from the nearest provider. Throws when called
 * outside a RouterProvider so missing wiring fails loudly in development.
 */
export function useRouter(): AppRouter {
  const router = useOptionalRouter();
  if (!router) {
    throw new Error("useRouter must be used within a RouterProvider.");
  }
  return router;
}
