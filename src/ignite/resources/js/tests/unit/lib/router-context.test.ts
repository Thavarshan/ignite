import { describe, expect, it } from "vitest";
import { formatUrl, queryFromSearch } from "@/lib/router-context";

describe("queryFromSearch", () => {
  it("parses repeated query values as arrays", () => {
    expect(queryFromSearch("")).toEqual({});
    expect(queryFromSearch("?next=%2Fdashboard&tag=one&tag=two")).toEqual({
      next: "/dashboard",
      tag: ["one", "two"],
    });
  });
});

describe("formatUrl", () => {
  it("returns string destinations unchanged", () => {
    expect(formatUrl("/login?next=%2Fdashboard")).toBe(
      "/login?next=%2Fdashboard",
    );
  });

  it("builds query strings from objects and skips undefined values", () => {
    expect(
      formatUrl({
        pathname: "/login",
        query: { next: "/dashboard", count: 2, enabled: true, skip: undefined },
      }),
    ).toBe("/login?next=%2Fdashboard&count=2&enabled=true");
  });

  it("omits the question mark when the query is empty", () => {
    expect(formatUrl({ pathname: "/dashboard" })).toBe("/dashboard");
    expect(formatUrl({ pathname: "/dashboard", query: {} })).toBe(
      "/dashboard",
    );
  });
});
