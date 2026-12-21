import { act, renderHook } from "@testing-library/react";
import { fireEvent, render, screen } from "@testing-library/react";
import { Link } from "@/lib/link";
import { RouterProvider, useRouter } from "@/lib/router";
import { describe, expect, it, vi } from "vitest";

function useRouterWrapper() {
  return renderHook(() => useRouter(), {
    wrapper: ({ children }) => (
      <RouterProvider>{children}</RouterProvider>
    ),
  });
}

describe("RouterProvider", () => {
  it("exposes the current path, query, and asPath", () => {
    window.history.replaceState(null, "", "/dashboard?tab=two&tag=a&tag=b");
    const { result } = useRouterWrapper();

    expect(result.current.pathname).toBe("/dashboard");
    expect(result.current.asPath).toBe("/dashboard?tab=two&tag=a&tag=b");
    expect(result.current.isReady).toBe(true);
    expect(result.current.query).toEqual({
      tab: "two",
      tag: ["a", "b"],
    });
  });

  it("uses a custom resolver for pathname and query", () => {
    window.history.replaceState(null, "", "/users/ada?tab=profile");
    const resolve = vi.fn((pathname: string) => ({
      pathname: "/users/[username]",
      query: { username: pathname.split("/")[2], tab: "resolved" },
    }));
    const { result } = renderHook(() => useRouter(), {
      wrapper: ({ children }) => (
        <RouterProvider resolve={resolve}>{children}</RouterProvider>
      ),
    });

    expect(result.current.pathname).toBe("/users/[username]");
    expect(result.current.query).toEqual({
      username: "ada",
      tab: "profile",
    });
    expect(resolve).toHaveBeenCalledWith("/users/ada");
  });

  it("pushes string and object destinations into browser history", async () => {
    window.history.replaceState(null, "", "/");
    const pushState = vi.spyOn(window.history, "pushState");
    const { result } = useRouterWrapper();

    await act(async () => {
      await result.current.push("/users/ada?tag=one");
    });
    expect(window.location.pathname).toBe("/users/ada");
    expect(window.location.search).toBe("?tag=one");
    expect(result.current.asPath).toBe("/users/ada?tag=one");
    expect(pushState).toHaveBeenCalled();

    await act(async () => {
      await result.current.push({
        pathname: "/login",
        query: { next: "/dashboard" },
      });
    });
    expect(window.location.pathname).toBe("/login");
    expect(window.location.search).toBe("?next=%2Fdashboard");
    pushState.mockRestore();
  });

  it("replaces history and ignores a navigation to the current URL", async () => {
    window.history.replaceState(null, "", "/dashboard");
    const replaceState = vi.spyOn(window.history, "replaceState");
    const pushState = vi.spyOn(window.history, "pushState");
    const { result } = useRouterWrapper();

    await act(async () => {
      await expect(result.current.replace("/login")).resolves.toBe(true);
    });
    expect(window.location.pathname).toBe("/login");
    expect(replaceState).toHaveBeenCalledTimes(1);

    await act(async () => {
      await expect(result.current.push("/login")).resolves.toBe(true);
    });
    expect(pushState).not.toHaveBeenCalled();

    replaceState.mockRestore();
    pushState.mockRestore();
  });

  it("updates when the browser emits popstate", () => {
    window.history.replaceState(null, "", "/");
    const { result } = useRouterWrapper();
    expect(result.current.pathname).toBe("/");

    act(() => {
      window.history.replaceState(null, "", "/login?next=%2Fdashboard");
      window.dispatchEvent(new PopStateEvent("popstate"));
    });

    expect(result.current.pathname).toBe("/login");
    expect(result.current.query).toEqual({ next: "/dashboard" });
  });
});

describe("useRouter", () => {
  it("throws outside a RouterProvider", () => {
    const consoleError = vi.spyOn(console, "error").mockImplementation(
      () => undefined,
    );
    expect(() => renderHook(() => useRouter())).toThrow(
      "useRouter must be used within a RouterProvider.",
    );
    consoleError.mockRestore();
  });
});

describe("Link", () => {
  it("renders an anchor and intercepts plain clicks inside a router", async () => {
    window.history.replaceState(null, "", "/");
    const onClick = vi.fn();
    render(
      <RouterProvider>
        <Link href="/login?next=%2Fdashboard" onClick={onClick}>
          Sign in
        </Link>
      </RouterProvider>,
    );

    const link = screen.getByRole("link", { name: "Sign in" });
    expect(link).toHaveAttribute("href", "/login?next=%2Fdashboard");
    fireEvent.click(link);
    expect(onClick).toHaveBeenCalled();

    await act(async () => {
      await Promise.resolve();
    });
    expect(window.location.pathname).toBe("/login");
  });

  it("does not intercept modified clicks, prefetched callbacks, or external targets", () => {
    window.history.replaceState(null, "", "/");
    const { container } = render(
      <RouterProvider>
        <Link href="/login">Modified</Link>
        <Link
          href="/register"
          target="_blank"
          rel="noreferrer"
        >
          External
        </Link>
        <Link
          href="/account"
          onClick={(event) => {
            event.preventDefault();
          }}
        >
          Cancelled
        </Link>
      </RouterProvider>,
    );

    const [modified, external, cancelled] = container.querySelectorAll("a");
    const metaClick = new MouseEvent("click", {
      bubbles: true,
      cancelable: true,
      button: 0,
      metaKey: true,
    });
    modified.dispatchEvent(metaClick);
    expect(metaClick.defaultPrevented).toBe(false);
    expect(window.location.pathname).toBe("/");

    const externalClick = new MouseEvent("click", {
      bubbles: true,
      cancelable: true,
      button: 0,
    });
    external.dispatchEvent(externalClick);
    expect(window.location.pathname).toBe("/");

    const cancelledClick = new MouseEvent("click", {
      bubbles: true,
      cancelable: true,
      button: 0,
    });
    cancelled.dispatchEvent(cancelledClick);
    expect(window.location.pathname).toBe("/");
  });

  it("renders a plain anchor without a mounted router", () => {
    render(<Link href={{ pathname: "/users", query: { page: 2 } }}>Users</Link>);
    expect(screen.getByRole("link", { name: "Users" })).toHaveAttribute(
      "href",
      "/users?page=2",
    );
  });
});
