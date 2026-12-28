import { createContext, useContext } from "react";

/**
 * Parsed query values as exposed to page components. Repeated query
 * parameters keep every value in order.
 */
export type RouterQuery = Record<string, string | string[] | undefined>;

/**
 * Destination accepted by navigation helpers. An object destination builds
 * a query string from its ``query`` mapping.
 */
export type RouterUrl =
  | string
  | {
      pathname: string;
      query?: Record<string, string | number | boolean | undefined>;
    };

/**
 * Router interface consumed by pages, hooks and layout components.
 */
export interface AppRouter {
  pathname: string;
  asPath: string;
  isReady: boolean;
  isNavigating: boolean;
  query: RouterQuery;
  push: (url: RouterUrl) => Promise<boolean>;
  replace: (url: RouterUrl) => Promise<boolean>;
}

/**
 * Maps an actual pathname to the matched route pattern and dynamic
 * parameters.
 */
export type RouteResolver = (pathname: string) => {
  pathname: string;
  query: RouterQuery;
};

/**
 * Shares the active router with links and pages. Exposed so the provider
 * can be implemented in its own module.
 */
export const RouterContext = createContext<AppRouter | null>(null);

/**
 * Convert a URL search string into query values. Repeated keys become
 * arrays so callers can read the first value when needed.
 */
export function queryFromSearch(search: string): RouterQuery {
  const query = new Map<string, string | string[]>();
  for (const [key, value] of new URLSearchParams(search)) {
    const existing = query.get(key);
    if (existing === undefined) {
      query.set(key, value);
    } else if (Array.isArray(existing)) {
      existing.push(value);
    } else {
      query.set(key, [existing, value]);
    }
  }
  return Object.fromEntries(query);
}

/**
 * Build a browser path from a string or URL object destination.
 */
export function formatUrl(url: RouterUrl): string {
  if (typeof url === "string") {
    return url;
  }
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(url.query ?? {})) {
    if (value !== undefined) {
      search.set(key, String(value));
    }
  }
  const query = search.toString();
  return query ? `${url.pathname}?${query}` : url.pathname;
}

/**
 * Return the active router or null when no provider is mounted. Used by
 * links so standalone renders still produce plain anchors.
 */
export function useOptionalRouter(): AppRouter | null {
  return useContext(RouterContext);
}
