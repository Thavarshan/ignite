import { describe, expect, it } from "vitest";
import { namedInput } from "@/lib/named-input";

describe("namedInput", () => {
  it("trims the name and description", () => {
    expect(namedInput("  General  ", "  Chat about anything.  ")).toEqual({
      name: "General",
      description: "Chat about anything.",
    });
  });

  it("sends an empty or blank description as null", () => {
    expect(namedInput("General", "")).toEqual({
      name: "General",
      description: null,
    });
    expect(namedInput("General", "   ")).toEqual({
      name: "General",
      description: null,
    });
  });
});
