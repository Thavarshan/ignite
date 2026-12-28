import { describe, expect, it } from "vitest";
import type { ComponentType } from "react";
import { matchRoute, pathSegments, type RouteDefinition } from "@/lib/routes";

function page(name: string): ComponentType<Record<string, never>> {
  function NamedPage() {
    return <p>{name}</p>;
  }
  return NamedPage;
}

const routes: RouteDefinition[] = [
  { segments: [], pattern: "/", page: page("home") },
  { segments: ["users", ":username"], pattern: "/users/[username]", page: page("user") },
];

describe("pathSegments", () => {
  it("splits paths and ignores trailing slashes", () => {
    expect(pathSegments("/")).toEqual([]);
    expect(pathSegments("/users/ada/")).toEqual(["users", "ada"]);
    expect(pathSegments("/a//b")).toEqual(["a", "b"]);
  });
});

describe("matchRoute", () => {
  it("matches static routes and decodes dynamic values", () => {
    expect(matchRoute(routes, "/")).toEqual({ pattern: "/", query: {} });
    expect(matchRoute(routes, "/users/ada%20one")).toEqual({
      pattern: "/users/[username]",
      query: { username: "ada one" },
    });
  });

  it("returns null when no route matches", () => {
    expect(matchRoute(routes, "/missing")).toBeNull();
    expect(
      matchRoute(
        [{ segments: ["settings"], pattern: "/settings", page: page("settings") }],
        "/profile",
      ),
    ).toBeNull();
    expect(matchRoute(routes, "/users")).toBeNull();
    expect(matchRoute(routes, "/users/%E0%A4%A")).toBeNull();
  });
});
