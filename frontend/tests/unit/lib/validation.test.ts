import { describe, expect, it } from "vitest";
import {
  collectErrors,
  validateConfirmation,
  validateEmail,
  validateName,
  validatePassword,
} from "@/lib/validation";

describe("validateName", () => {
  it("accepts a name", () => {
    expect(validateName("Ada")).toBeNull();
  });

  it("rejects a blank name", () => {
    expect(validateName("")).toBe("Name is required.");
    expect(validateName("   ")).toBe("Name is required.");
  });

  it("accepts a name of exactly 255 characters and rejects 256", () => {
    expect(validateName("a".repeat(255))).toBeNull();
    expect(validateName("a".repeat(256))).toBe(
      "Name must be at most 255 characters.",
    );
  });
});

describe("validateEmail", () => {
  it("accepts an address", () => {
    expect(validateEmail("ada@example.com")).toBeNull();
  });

  it("rejects a blank address", () => {
    expect(validateEmail("  ")).toBe("Email is required.");
  });

  it("rejects addresses shorter than 3 or longer than 255 characters", () => {
    expect(validateEmail("a@")).toBe(
      "Email must be between 3 and 255 characters.",
    );
    expect(validateEmail(`${"a".repeat(251)}@b.co`)).toBe(
      "Email must be between 3 and 255 characters.",
    );
    expect(validateEmail(`${"a".repeat(250)}@b.co`)).toBeNull();
  });

  it("rejects text that is not shaped like an address", () => {
    expect(validateEmail("ada.example.com")).toBe(
      "Enter a valid email address.",
    );
    expect(validateEmail("ada@example")).toBe("Enter a valid email address.");
    expect(validateEmail("ada @example.com")).toBe(
      "Enter a valid email address.",
    );
  });
});

describe("validatePassword", () => {
  it("accepts any password when no minimum is given", () => {
    expect(validatePassword("x")).toBeNull();
  });

  it("uses Password in messages by default", () => {
    expect(validatePassword("")).toBe("Password is required.");
  });

  it("uses the given label in messages", () => {
    expect(validatePassword("", { label: "New password" })).toBe(
      "New password is required.",
    );
  });

  it("enforces the minimum length", () => {
    expect(validatePassword("short", { minLength: 8 })).toBe(
      "Password must be at least 8 characters.",
    );
    expect(
      validatePassword("eight-ch", { label: "New password", minLength: 8 }),
    ).toBeNull();
  });

  it("rejects passwords longer than 72 bytes", () => {
    expect(validatePassword("p".repeat(73))).toBe(
      "Password must be at most 72 bytes.",
    );
    expect(validatePassword("p".repeat(72))).toBeNull();
  });

  it("counts bytes, not characters, for multi-byte passwords", () => {
    expect(validatePassword("😀".repeat(18))).toBeNull();
    expect(validatePassword("😀".repeat(19))).toBe(
      "Password must be at most 72 bytes.",
    );
  });
});

describe("collectErrors", () => {
  it("keeps only the entries that have a message", () => {
    expect(
      collectErrors({
        name: "Name is required.",
        email: null,
        password: "",
        confirmation: "Passwords differ.",
      }),
    ).toEqual({
      name: "Name is required.",
      confirmation: "Passwords differ.",
    });
  });

  it("returns an empty object when every check passes", () => {
    expect(collectErrors({ name: null, email: null })).toEqual({});
  });
});

describe("validateConfirmation", () => {
  const messages = { missing: "Confirm it.", mismatch: "Does not match." };

  it("asks for a confirmation when it is empty", () => {
    expect(validateConfirmation("secret", "", messages)).toBe("Confirm it.");
  });

  it("reports a mismatch when the values differ", () => {
    expect(validateConfirmation("secret", "secrte", messages)).toBe(
      "Does not match.",
    );
  });

  it("returns null when the values match", () => {
    expect(validateConfirmation("secret", "secret", messages)).toBeNull();
  });
});
