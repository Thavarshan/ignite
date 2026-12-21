import { describe, expect, it } from "vitest";
import { cn } from "@/lib/utils";

describe("cn", () => {
  it("joins class names and skips falsy values", () => {
    expect(cn("rounded", false, undefined, "border")).toBe("rounded border");
  });

  it("keeps the last of two conflicting Tailwind classes", () => {
    expect(cn("px-2 text-sm", "px-4")).toBe("text-sm px-4");
  });

  it("accepts conditional object syntax", () => {
    expect(cn("base", { hidden: false, block: true })).toBe("base block");
  });
});
