import { act, renderHook, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { Toaster } from "sonner";
import type { ReactNode } from "react";
import { useSaveAction } from "@/hooks/use-save-action";
import { ApiError } from "@/lib/api";

function renderSaveAction() {
  return renderHook(() => useSaveAction(), {
    wrapper: ({ children }: { children: ReactNode }) => (
      <>
        {children}
        <Toaster />
      </>
    ),
  });
}

function deferred<T>() {
  let resolve: (value: T) => void = () => undefined;
  const promise = new Promise<T>((res) => {
    resolve = res;
  });
  return { promise, resolve };
}

describe("useSaveAction", () => {
  it("is idle until a save runs", () => {
    const { result } = renderSaveAction();

    expect(result.current.pending).toBe(false);
  });

  it("shows the success message and passes the result on", async () => {
    const { result } = renderSaveAction();
    const onSuccess = vi.fn();

    await act(async () => {
      await result.current.run(
        () => Promise.resolve({ id: 4 }),
        "Channel saved.",
        onSuccess,
      );
    });

    expect(await screen.findByText("Channel saved.")).toBeInTheDocument();
    expect(onSuccess).toHaveBeenCalledWith({ id: 4 });
    expect(result.current.pending).toBe(false);
  });

  it("is pending while the request runs", async () => {
    const { result } = renderSaveAction();
    const response = deferred<null>();
    let save: Promise<void> = Promise.resolve();

    act(() => {
      save = result.current.run(
        () => response.promise,
        "Saved.",
        () => undefined,
      );
    });
    expect(result.current.pending).toBe(true);

    await act(async () => {
      response.resolve(null);
      await save;
    });
    expect(result.current.pending).toBe(false);
  });

  it("shows the API error message and skips onSuccess on failure", async () => {
    const { result } = renderSaveAction();
    const onSuccess = vi.fn();

    await act(async () => {
      await result.current.run(
        () => Promise.reject(new ApiError(409, "duplicate", "Name is taken.")),
        "Never shown.",
        onSuccess,
      );
    });

    expect(await screen.findByText("Name is taken.")).toBeInTheDocument();
    expect(screen.queryByText("Never shown.")).not.toBeInTheDocument();
    expect(onSuccess).not.toHaveBeenCalled();
    expect(result.current.pending).toBe(false);
  });

  it("shows the message of an unexpected error", async () => {
    const { result } = renderSaveAction();

    await act(async () => {
      await result.current.run(
        () => Promise.reject(new Error("socket hang up")),
        "Saved.",
        () => undefined,
      );
    });

    expect(await screen.findByText("socket hang up")).toBeInTheDocument();
    expect(result.current.pending).toBe(false);
  });
});
