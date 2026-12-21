import { describe, expect, it } from "vitest";
import { safeNextPath, withNextPath } from "@/lib/navigation";

describe("safeNextPath", () => {
  it("returns null when there is no value", () => {
    expect(safeNextPath(undefined)).toBeNull();
    expect(safeNextPath("")).toBeNull();
    expect(safeNextPath([])).toBeNull();
  });

  it("keeps same-site paths, including their query strings", () => {
    expect(safeNextPath("/dashboard")).toBe("/dashboard");
    expect(safeNextPath("/channels/general?page=2")).toBe(
      "/channels/general?page=2",
    );
    expect(safeNextPath("/loginhelp")).toBe("/loginhelp");
  });

  it("uses the first entry when given a list", () => {
    expect(safeNextPath(["/threads", "/evil"])).toBe("/threads");
  });

  it("rejects values that do not start with a slash", () => {
    expect(safeNextPath("dashboard")).toBeNull();
    expect(safeNextPath("https://evil.example")).toBeNull();
  });

  it("rejects protocol-relative URLs", () => {
    expect(safeNextPath("//evil.example/path")).toBeNull();
  });

  it("rejects paths with backslashes", () => {
    expect(safeNextPath("/\\evil.example")).toBeNull();
    expect(safeNextPath("/dashboard\\x")).toBeNull();
  });

  it("rejects the login and register pages", () => {
    expect(safeNextPath("/login")).toBeNull();
    expect(safeNextPath("/login?next=/dashboard")).toBeNull();
    expect(safeNextPath("/register")).toBeNull();
    expect(safeNextPath("/register?next=/dashboard")).toBeNull();
  });
});

describe("withNextPath", () => {
  it("returns the path unchanged when there is no next path", () => {
    expect(withNextPath("/login", null)).toBe("/login");
  });

  it("adds an encoded next query parameter", () => {
    expect(withNextPath("/login", "/channels/general?page=2")).toBe(
      "/login?next=%2Fchannels%2Fgeneral%3Fpage%3D2",
    );
  });
});
