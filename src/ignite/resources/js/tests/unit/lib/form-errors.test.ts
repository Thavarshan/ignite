import { describe, expect, it } from "vitest";
import { ApiError } from "@/lib/api/client";
import { describeFormError } from "@/lib/form-errors";

describe("describeFormError", () => {
  it("gives a generic message for errors that are not from the API", () => {
    expect(describeFormError(new Error("socket hang up"))).toEqual({
      message: "Something went wrong. Please try again.",
      fields: {},
    });
  });

  it("returns the API message when there are no field errors", () => {
    expect(
      describeFormError(new ApiError(500, "server", "Try again later.")),
    ).toEqual({ message: "Try again later.", fields: {} });
  });

  it("maps the first message of each field and drops empty lists", () => {
    const error = new ApiError(422, "invalid", "Check the form.", {
      name: ["Required.", "Too short."],
      description: [],
    });

    expect(describeFormError(error)).toEqual({
      message: null,
      fields: { name: "Required." },
    });
  });

  it("keeps only the fields that are known", () => {
    const error = new ApiError(422, "invalid", "Check the form.", {
      name: ["Required."],
      nickname: ["Taken."],
    });

    expect(describeFormError(error, ["name"])).toEqual({
      message: null,
      fields: { name: "Required." },
    });
  });

  it("falls back to the API message when no known field has an error", () => {
    const error = new ApiError(422, "invalid", "Check the form.", {
      nickname: ["Taken."],
    });

    expect(describeFormError(error, ["name"])).toEqual({
      message: "Check the form.",
      fields: {},
    });
  });

  it("puts the message on the email field for a duplicate address", () => {
    const error = new ApiError(
      409,
      "email_already_registered",
      "That email is already in use.",
    );

    expect(describeFormError(error, ["email", "password"])).toEqual({
      message: null,
      fields: { email: "That email is already in use." },
    });
  });

  it("does not attach a duplicate address error when email is not a known field", () => {
    const error = new ApiError(
      409,
      "email_already_registered",
      "That email is already in use.",
    );

    expect(describeFormError(error, ["name"])).toEqual({
      message: "That email is already in use.",
      fields: {},
    });
  });

  it("attaches a duplicate address error to all fields when none are restricted", () => {
    const error = new ApiError(
      409,
      "email_already_registered",
      "That email is already in use.",
    );

    expect(describeFormError(error)).toEqual({
      message: null,
      fields: { email: "That email is already in use." },
    });
  });

  it("shows the duplicate address message in place of a field message for email", () => {
    const error = new ApiError(
      409,
      "email_already_registered",
      "That email is already in use.",
      { email: ["Enter a valid email."] },
    );

    expect(describeFormError(error)).toEqual({
      message: null,
      fields: { email: "That email is already in use." },
    });
  });
});
