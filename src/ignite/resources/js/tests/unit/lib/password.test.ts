import { afterEach, describe, expect, it, vi } from "vitest";
import {
  GENERATED_PASSWORD_LENGTH,
  generatePassword,
  passwordStrength,
} from "@/lib/password";

afterEach(() => {
  vi.restoreAllMocks();
});

describe("generatePassword", () => {
  it("makes a password of the default length", () => {
    expect(generatePassword()).toHaveLength(GENERATED_PASSWORD_LENGTH);
  });

  it("honours a requested length", () => {
    expect(generatePassword(12)).toHaveLength(12);
  });

  it("includes a lowercase letter, an uppercase letter, a digit and a symbol", () => {
    for (let run = 0; run < 25; run += 1) {
      const password = generatePassword();
      expect(password).toMatch(/[a-z]/);
      expect(password).toMatch(/[A-Z]/);
      expect(password).toMatch(/[2-9]/);
      expect(password).toMatch(/[!@#$%^&*\-_=+?]/);
    }
  });

  it("leaves out characters that are easy to confuse", () => {
    for (let run = 0; run < 25; run += 1) {
      expect(generatePassword()).not.toMatch(/[01OlI]/);
    }
  });

  it("gives a different password each time", () => {
    expect(generatePassword()).not.toBe(generatePassword());
  });

  it("draws again when the random value would bias the choice", () => {
    const original = globalThis.crypto.getRandomValues.bind(globalThis.crypto);
    const spy = vi
      .spyOn(globalThis.crypto, "getRandomValues")
      .mockImplementationOnce((buffer) => {
        (buffer as Uint32Array)[0] = 0xffffffff;
        return buffer;
      })
      .mockImplementation(original);

    expect(generatePassword()).toHaveLength(GENERATED_PASSWORD_LENGTH);
    expect(spy.mock.calls.length).toBeGreaterThan(GENERATED_PASSWORD_LENGTH);
  });
});

describe("passwordStrength", () => {
  it.each([
    ["", 0, ""],
    ["short", 0, "Too short"],
    ["alllowercase", 1, "Weak"],
    ["Lowercase1", 2, "Fair"],
    ["Lowercase1!", 3, "Good"],
    ["Str0ng!Passw0rd#", 4, "Strong"],
  ])("rates %j as %i (%s)", (password, score, label) => {
    expect(passwordStrength(password)).toEqual({ score, label });
  });
});
