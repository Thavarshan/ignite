import type { ComponentType } from "react";
import { useRouter } from "@/lib/router";
import {
  matchRoute,
  type RouteDefinition,
  type RouteResolution,
} from "@/lib/routes";

/**
 * Resolve a browser pathname against ``routes``. Unknown paths resolve to
 * ``notFound``.
 */
export function resolveRoute(
  routes: readonly RouteDefinition[],
  notFound: RouteDefinition,
  pathname: string,
): RouteResolution {
  const matched = matchRoute(routes, pathname);
  const route = matched
    ? (routes.find((item) => item.pattern === matched.pattern) ?? notFound)
    : notFound;
  return {
    pattern: route.pattern,
    query: matched?.query ?? {},
    page: route.page,
  };
}

/**
 * Resolve a route for the router's current pathname. The router stores the
 * pattern in ``pathname``, so look it up directly.
 */
export function routeForPattern(
  routes: readonly RouteDefinition[],
  notFound: RouteDefinition,
  pattern: string,
): ComponentType<Record<string, never>> {
  if (pattern === notFound.pattern) {
    return notFound.page;
  }
  return (
    routes.find((route) => route.pattern === pattern)?.page ?? notFound.page
  );
}

interface RoutedPageProps {
  routes: readonly RouteDefinition[];
  notFound: RouteDefinition;
}

/**
 * Render the component for the current router state.
 */
export function RoutedPage({ routes, notFound }: RoutedPageProps) {
  const router = useRouter();
  const Page = routeForPattern(routes, notFound, router.pathname);
  return <Page />;
}
