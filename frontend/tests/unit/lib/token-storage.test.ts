import { afterEach, describe, expect, it, vi } from "vitest";
import { readStoredToken, writeStoredToken } from "@/lib/token-storage";

const KEY = "ignite.token";

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("readStoredToken", () => {
  it("returns the saved token", () => {
    window.localStorage.setItem(KEY, "abc");

    expect(readStoredToken()).toBe("abc");
  });

  it("returns null when no token is saved", () => {
    expect(readStoredToken()).toBeNull();
  });

  it("returns null when storage cannot be read", () => {
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(() => {
      throw new DOMException("Access denied.", "SecurityError");
    });

    expect(readStoredToken()).toBeNull();
  });

  it("returns null on the server", () => {
    window.localStorage.setItem(KEY, "abc");
    vi.stubGlobal("window", undefined);

    expect(readStoredToken()).toBeNull();
  });
});

describe("writeStoredToken", () => {
  it("saves the token", () => {
    writeStoredToken("abc");

    expect(window.localStorage.getItem(KEY)).toBe("abc");
  });

  it("removes the saved token when given null", () => {
    window.localStorage.setItem(KEY, "abc");

    writeStoredToken(null);

    expect(window.localStorage.getItem(KEY)).toBeNull();
  });

  it("ignores storage that refuses writes", () => {
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(() => {
      throw new DOMException("Quota exceeded.", "QuotaExceededError");
    });

    expect(() => {
      writeStoredToken("abc");
    }).not.toThrow();
    expect(window.localStorage.getItem(KEY)).toBeNull();
  });

  it("ignores storage that refuses removals", () => {
    window.localStorage.setItem(KEY, "abc");
    vi.spyOn(Storage.prototype, "removeItem").mockImplementation(() => {
      throw new DOMException("Access denied.", "SecurityError");
    });

    expect(() => {
      writeStoredToken(null);
    }).not.toThrow();
    expect(window.localStorage.getItem(KEY)).toBe("abc");
  });

  it("does nothing on the server", () => {
    const setItem = vi.spyOn(Storage.prototype, "setItem");
    vi.stubGlobal("window", undefined);

    expect(() => {
      writeStoredToken("abc");
    }).not.toThrow();
    vi.unstubAllGlobals();
    expect(setItem).not.toHaveBeenCalled();
    expect(window.localStorage.getItem(KEY)).toBeNull();
  });
});
