import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { RouterProvider } from "@/lib/router";
import {
  resolveRoute,
  routeForPattern,
  RoutedPage,
} from "@/lib/routes-react";
import type { RouteDefinition } from "@/lib/routes";

function HomePage() {
  return <p>Home page</p>;
}

function UserPage() {
  return <p>User page</p>;
}

function NotFoundPage() {
  return <p>Missing page</p>;
}

const routes: RouteDefinition[] = [
  { segments: [], pattern: "/", page: HomePage },
  { segments: ["users", ":username"], pattern: "/users/[username]", page: UserPage },
];

const notFound: RouteDefinition = {
  segments: ["404"],
  pattern: "/404",
  page: NotFoundPage,
};

describe("resolveRoute", () => {
  it("resolves matching routes and falls back to not found", () => {
    const home = resolveRoute(routes, notFound, "/");
    expect(home).toMatchObject({ pattern: "/", query: {} });
    expect(home.page).toBe(HomePage);

    const user = resolveRoute(routes, notFound, "/users/ada");
    expect(user).toMatchObject({ pattern: "/users/[username]", query: { username: "ada" } });
    expect(user.page).toBe(UserPage);

    const missing = resolveRoute(routes, notFound, "/missing");
    expect(missing).toMatchObject({ pattern: "/404", query: {} });
    expect(missing.page).toBe(NotFoundPage);
  });
});

describe("routeForPattern", () => {
  it("looks up a page by pattern and defaults to not found", () => {
    expect(routeForPattern(routes, notFound, "/")).toBe(HomePage);
    expect(routeForPattern(routes, notFound, "/users/[username]")).toBe(UserPage);
    expect(routeForPattern(routes, notFound, "/404")).toBe(NotFoundPage);
    expect(routeForPattern(routes, notFound, "/unknown")).toBe(NotFoundPage);
  });
});

describe("RoutedPage", () => {
  it("renders the page for the current router pathname", () => {
    window.history.replaceState(null, "", "/users/ada");
    render(
      <RouterProvider
        resolve={(pathname) => {
          const resolved = resolveRoute(routes, notFound, pathname);
          return { pathname: resolved.pattern, query: resolved.query };
        }}
      >
        <RoutedPage routes={routes} notFound={notFound} />
      </RouterProvider>,
    );
    expect(screen.getByText("User page")).toBeInTheDocument();
  });

  it("renders the not found page for an unknown path", () => {
    window.history.replaceState(null, "", "/nowhere");
    render(
      <RouterProvider
        resolve={(pathname) => {
          const resolved = resolveRoute(routes, notFound, pathname);
          return { pathname: resolved.pattern, query: resolved.query };
        }}
      >
        <RoutedPage routes={routes} notFound={notFound} />
      </RouterProvider>,
    );
    expect(screen.getByText("Missing page")).toBeInTheDocument();
  });
});
