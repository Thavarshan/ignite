import { act, renderHook } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { useFormSubmission } from "@/hooks/use-form-submission";
import { ApiError } from "@/lib/api";

function deferred<T>() {
  let resolve: (value: T) => void = () => undefined;
  let reject: (reason: unknown) => void = () => undefined;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

describe("useFormSubmission", () => {
  it("starts with no errors and not submitting", () => {
    const { result } = renderHook(() => useFormSubmission());

    expect(result.current.fieldErrors).toEqual({});
    expect(result.current.formError).toBeNull();
    expect(result.current.submitting).toBe(false);
  });

  it("shows validation errors without sending the request", async () => {
    const request = vi.fn(() => Promise.resolve("ok"));
    const { result } = renderHook(() => useFormSubmission());

    await act(async () => {
      await result.current.submit({ name: "Name is required." }, request, [
        "name",
      ]);
    });

    expect(result.current.fieldErrors).toEqual({
      name: "Name is required.",
    });
    expect(result.current.formError).toBeNull();
    expect(result.current.submitting).toBe(false);
    expect(request).not.toHaveBeenCalled();
  });

  it("runs the request when there are no validation errors", async () => {
    const request = vi.fn(() => Promise.resolve("ok"));
    const { result } = renderHook(() => useFormSubmission());

    await act(async () => {
      await result.current.submit({}, request, ["name"]);
    });

    expect(request).toHaveBeenCalledTimes(1);
    expect(result.current.fieldErrors).toEqual({});
    expect(result.current.formError).toBeNull();
    expect(result.current.submitting).toBe(false);
  });

  it("reports submitting while the request is in flight", async () => {
    const pending = deferred<null>();
    const { result } = renderHook(() => useFormSubmission());

    let submission: Promise<void> = Promise.resolve();
    act(() => {
      submission = result.current.submit({}, () => pending.promise, []);
    });
    expect(result.current.submitting).toBe(true);

    await act(async () => {
      pending.resolve(null);
      await submission;
    });
    expect(result.current.submitting).toBe(false);
  });

  it("maps API field errors onto the known fields", async () => {
    const request = () =>
      Promise.reject(
        new ApiError(422, "invalid", "Check the form.", {
          name: ["Too short."],
          nickname: ["Taken."],
        }),
      );
    const { result } = renderHook(() => useFormSubmission());

    await act(async () => {
      await result.current.submit({}, request, ["name"]);
    });

    expect(result.current.fieldErrors).toEqual({ name: "Too short." });
    expect(result.current.formError).toBeNull();
    expect(result.current.submitting).toBe(false);
  });

  it("shows the API message as the form error when no field matches", async () => {
    const request = () =>
      Promise.reject(new ApiError(500, "server", "Try again later."));
    const { result } = renderHook(() => useFormSubmission());

    await act(async () => {
      await result.current.submit({}, request, ["name"]);
    });

    expect(result.current.fieldErrors).toEqual({});
    expect(result.current.formError).toBe("Try again later.");
  });

  it("shows a generic message for errors that are not from the API", async () => {
    const request = () => Promise.reject(new Error("socket hang up"));
    const { result } = renderHook(() => useFormSubmission());

    await act(async () => {
      await result.current.submit({}, request, ["name"]);
    });

    expect(result.current.formError).toBe(
      "Something went wrong. Please try again.",
    );
    expect(result.current.submitting).toBe(false);
  });

  it("clears the previous form error when submitting again", async () => {
    const { result } = renderHook(() => useFormSubmission());
    await act(async () => {
      await result.current.submit(
        {},
        () => Promise.reject(new ApiError(500, "server", "Try again later.")),
        [],
      );
    });
    expect(result.current.formError).toBe("Try again later.");

    const retry = deferred<null>();
    let submission: Promise<void> = Promise.resolve();
    act(() => {
      submission = result.current.submit({}, () => retry.promise, []);
    });

    expect(result.current.formError).toBeNull();
    await act(async () => {
      retry.resolve(null);
      await submission;
    });
  });
});
