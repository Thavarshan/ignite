import { renderHook, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "@/contexts/auth-context";
import { useAuthPage } from "@/hooks/use-auth-page";
import { signIn } from "../../support/session";
import { server } from "../../support/server";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/login",
    asPath: "/login",
    isReady: true,
    query: {},
    push: vi.fn<(url: unknown) => Promise<boolean>>(() =>
      Promise.resolve(true),
    ),
    replace: vi.fn<(url: unknown) => Promise<boolean>>(() =>
      Promise.resolve(true),
    ),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

beforeEach(() => {
  mocks.router.isReady = true;
  mocks.router.query = {};
  mocks.router.replace.mockClear();
});

function renderAuthPage() {
  return renderHook(() => useAuthPage(), { wrapper: AuthProvider });
}

describe("useAuthPage", () => {
  it("shows the form for a signed-out visitor and reads the safe next path", async () => {
    mocks.router.query = { next: "/channels/general" };

    const { result } = renderAuthPage();

    expect(result.current).toEqual({
      nextPath: "/channels/general",
      checking: true,
    });
    await waitFor(() => {
      expect(result.current.checking).toBe(false);
    });
    expect(result.current.nextPath).toBe("/channels/general");
    expect(mocks.router.replace).not.toHaveBeenCalled();
  });

  it("uses the first value when next is repeated", async () => {
    mocks.router.query = { next: ["/threads/1", "/threads/2"] };

    const { result } = renderAuthPage();

    expect(result.current.nextPath).toBe("/threads/1");
    await waitFor(() => {
      expect(result.current.checking).toBe(false);
    });
  });

  it("drops an unsafe next path", async () => {
    mocks.router.query = { next: "https://evil.example" };

    const { result } = renderAuthPage();

    expect(result.current.nextPath).toBeNull();
    await waitFor(() => {
      expect(result.current.checking).toBe(false);
    });
  });

  it("sends a signed-in user to the next path", async () => {
    server.use(...signIn());
    mocks.router.query = { next: "/threads/1" };

    const { result } = renderAuthPage();

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/threads/1");
    });
    expect(result.current).toEqual({ nextPath: "/threads/1", checking: true });
  });

  it("sends a signed-in user to the dashboard when there is no next path", async () => {
    server.use(...signIn());

    const { result } = renderAuthPage();

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/dashboard");
    });
    expect(result.current).toEqual({ nextPath: null, checking: true });
  });

  it("waits for the router to be ready before reading the query", async () => {
    server.use(...signIn());
    mocks.router.isReady = false;
    mocks.router.query = { next: "/threads/1" };

    const { result } = renderAuthPage();

    await waitFor(() => {
      expect(result.current.checking).toBe(true);
    });
    expect(result.current.nextPath).toBeNull();
    expect(mocks.router.replace).not.toHaveBeenCalled();
  });
});
