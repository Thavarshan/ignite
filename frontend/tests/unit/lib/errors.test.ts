import { describe, expect, it } from "vitest";
import { ApiError } from "@/lib/api";
import { errorMessage } from "@/lib/errors";

describe("errorMessage", () => {
  it("returns the message of an ApiError", () => {
    expect(errorMessage(new ApiError(422, "invalid", "Check the form."))).toBe(
      "Check the form.",
    );
  });

  it("returns the message of a plain Error", () => {
    expect(errorMessage(new Error("Disk full."))).toBe("Disk full.");
  });

  it("falls back to a generic message for anything else", () => {
    expect(errorMessage("boom")).toBe(
      "Something went wrong. Please try again.",
    );
    expect(errorMessage(undefined)).toBe(
      "Something went wrong. Please try again.",
    );
  });
});
