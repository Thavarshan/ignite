import type { ComponentType, LazyExoticComponent } from "react";
import type { RouterQuery } from "@/lib/router-context";

export type RoutePage =
  | ComponentType<Record<string, never>>
  | LazyExoticComponent<ComponentType<Record<string, never>>>;

/**
 * One page route: its URL segments, route pattern, and component.
 */
export interface RouteDefinition {
  segments: string[];
  pattern: string;
  page: RoutePage;
}

/**
 * Result of resolving a browser pathname to a route.
 */
export interface RouteResolution {
  pattern: string;
  query: RouterQuery;
  page: RoutePage;
}

function matchSegments(
  pattern: string[],
  actual: string[],
): RouterQuery | null {
  if (pattern.length !== actual.length) {
    return null;
  }
  const entries: [string, string][] = [];
  const actualValues = actual.values();
  for (const rawPattern of pattern) {
    const next = actualValues.next();
    if (next.done) {
      return null;
    }
    const rawValue = next.value;
    if (rawPattern.startsWith(":")) {
      try {
        entries.push([rawPattern.slice(1), decodeURIComponent(rawValue)]);
      } catch {
        return null;
      }
    } else if (rawPattern !== rawValue) {
      return null;
    }
  }
  return Object.fromEntries(entries);
}

/**
 * Split a pathname into non-empty URL segments, ignoring trailing slashes.
 */
export function pathSegments(pathname: string): string[] {
  const trimmed = pathname === "/" ? pathname : pathname.replace(/\/+$/, "");
  return trimmed.split("/").filter(Boolean);
}

/**
 * Find the route matching ``pathname`` and extract its dynamic parameters.
 * Returns null when no route matches.
 */
export function matchRoute(
  routes: readonly RouteDefinition[],
  pathname: string,
): { pattern: string; query: RouterQuery } | null {
  const segments = pathSegments(pathname);
  for (const route of routes) {
    const query = matchSegments(route.segments, segments);
    if (query) {
      return { pattern: route.pattern, query };
    }
  }
  return null;
}
