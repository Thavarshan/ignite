import { act, renderHook, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { useApiResource } from "@/hooks/use-api-resource";

function deferred<T>() {
  let resolve: (value: T) => void = () => undefined;
  let reject: (reason: unknown) => void = () => undefined;
  const promise = new Promise<T>((res, rej) => {
    resolve = res;
    reject = rej;
  });
  return { promise, resolve, reject };
}

describe("useApiResource", () => {
  it("does nothing when the key is null", async () => {
    const load = vi.fn(() => Promise.resolve("never"));

    const { result } = renderHook(() => useApiResource(null, load));

    expect(result.current.loading).toBe(false);
    expect(result.current.data).toBeUndefined();
    await act(async () => {
      await Promise.resolve();
    });
    expect(load).not.toHaveBeenCalled();
  });

  it("loads data for a key and reports loading until it arrives", async () => {
    const pending = deferred<string>();
    const load = vi.fn(() => pending.promise);

    const { result } = renderHook(() => useApiResource("users", load));

    expect(result.current.loading).toBe(true);
    await act(async () => {
      pending.resolve("Ada");
      await pending.promise;
    });

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });
    expect(result.current.data).toBe("Ada");
    expect(result.current.error).toBeUndefined();
    expect(load).toHaveBeenCalledTimes(1);
  });

  it("keeps the error and no data when loading fails", async () => {
    const failure = new Error("Down.");
    const { result } = renderHook(() =>
      useApiResource("users", () => Promise.reject(failure)),
    );

    await waitFor(() => {
      expect(result.current.loading).toBe(false);
    });
    expect(result.current.error).toBe(failure);
    expect(result.current.data).toBeUndefined();
  });

  it("reloads the data and clears the previous error", async () => {
    let attempt = 0;
    const load = vi.fn(() => {
      attempt += 1;
      return attempt === 1
        ? Promise.reject(new Error("First try failed."))
        : Promise.resolve(`attempt ${attempt}`);
    });
    const { result } = renderHook(() => useApiResource("users", load));
    await waitFor(() => {
      expect(result.current.error).toBeInstanceOf(Error);
    });

    act(() => {
      result.current.reload();
    });

    await waitFor(() => {
      expect(result.current.data).toBe("attempt 2");
    });
    expect(result.current.error).toBeUndefined();
    expect(load).toHaveBeenCalledTimes(2);
  });

  it("loads again when the key changes", async () => {
    const loads: string[] = [];
    const { result, rerender } = renderHook(
      ({ id }: { id: string }) =>
        useApiResource(`user:${id}`, () => {
          loads.push(id);
          return Promise.resolve(`profile ${id}`);
        }),
      { initialProps: { id: "1" } },
    );
    await waitFor(() => {
      expect(result.current.data).toBe("profile 1");
    });

    rerender({ id: "2" });

    await waitFor(() => {
      expect(result.current.data).toBe("profile 2");
    });
    expect(loads).toEqual(["1", "2"]);
  });

  it("hides old data and loads immediately when the key changes", async () => {
    const next = deferred<string>();
    const { result, rerender } = renderHook(
      ({ id }: { id: string }) =>
        useApiResource(`user:${id}`, () =>
          id === "1" ? Promise.resolve("profile 1") : next.promise,
        ),
      { initialProps: { id: "1" } },
    );
    await waitFor(() => {
      expect(result.current.data).toBe("profile 1");
    });

    rerender({ id: "2" });

    expect(result.current.loading).toBe(true);
    expect(result.current.data).toBeUndefined();
    await act(async () => {
      next.resolve("profile 2");
      await next.promise;
    });
    expect(result.current.data).toBe("profile 2");
  });

  it("clears data when disabled and does not revive it when re-enabled", async () => {
    let finishReload: (value: string) => void = () => undefined;
    let attempts = 0;
    const reload = new Promise<string>((resolve) => {
      finishReload = resolve;
    });
    const initialProps: { key: string | null } = { key: "profile" };
    const { result, rerender } = renderHook(
      ({ key }: { key: string | null }) =>
        useApiResource(key, () => {
          attempts += 1;
          return attempts === 1
            ? Promise.resolve("profile data")
            : reload;
        }),
      { initialProps },
    );
    await waitFor(() => {
      expect(result.current.data).toBe("profile data");
    });

    rerender({ key: null });
    expect(result.current.data).toBeUndefined();
    expect(result.current.loading).toBe(false);

    rerender({ key: "profile" });
    expect(result.current.loading).toBe(true);
    expect(result.current.data).toBeUndefined();
    await act(async () => {
      finishReload("fresh profile data");
      await reload;
    });
    expect(result.current.data).toBe("fresh profile data");
  });

  it("ignores a stale response after the key has changed", async () => {
    const slow = deferred<string>();
    let started = false;
    const { result, rerender } = renderHook(
      ({ id }: { id: string }) =>
        useApiResource(`user:${id}`, () => {
          if (id === "old") {
            started = true;
            return slow.promise;
          }
          return Promise.resolve("fresh");
        }),
      { initialProps: { id: "old" } },
    );
    await waitFor(() => {
      expect(started).toBe(true);
    });

    rerender({ id: "new" });
    await waitFor(() => {
      expect(result.current.data).toBe("fresh");
    });
    await act(async () => {
      slow.resolve("stale");
      await slow.promise;
    });

    expect(result.current.data).toBe("fresh");
  });

  it("ignores a stale failure after the key has changed", async () => {
    const slow = deferred<string>();
    let started = false;
    const { result, rerender } = renderHook(
      ({ id }: { id: string }) =>
        useApiResource(`user:${id}`, () => {
          if (id === "old") {
            started = true;
            return slow.promise;
          }
          return Promise.resolve("fresh");
        }),
      { initialProps: { id: "old" } },
    );
    await waitFor(() => {
      expect(started).toBe(true);
    });

    rerender({ id: "new" });
    await waitFor(() => {
      expect(result.current.data).toBe("fresh");
    });
    await act(async () => {
      slow.reject(new Error("Late failure."));
      await slow.promise.catch(() => undefined);
    });

    expect(result.current.error).toBeUndefined();
    expect(result.current.data).toBe("fresh");
  });

  it("skips a load whose key changed before it started", async () => {
    const loads: string[] = [];
    const { result, rerender } = renderHook(
      ({ id }: { id: string }) =>
        useApiResource(`user:${id}`, () => {
          loads.push(id);
          return Promise.resolve(`profile ${id}`);
        }),
      { initialProps: { id: "1" } },
    );

    rerender({ id: "2" });

    await waitFor(() => {
      expect(result.current.data).toBe("profile 2");
    });
    expect(loads).toEqual(["2"]);
  });

  it("uses the latest load function on reload", async () => {
    const { result, rerender } = renderHook(
      ({ label }: { label: string }) =>
        useApiResource("items", () => Promise.resolve(label)),
      { initialProps: { label: "first" } },
    );
    await waitFor(() => {
      expect(result.current.data).toBe("first");
    });

    rerender({ label: "second" });
    act(() => {
      result.current.reload();
    });

    await waitFor(() => {
      expect(result.current.data).toBe("second");
    });
  });
});
