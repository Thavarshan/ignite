import { renderHook, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "@/contexts/auth-context";
import { useRequireAuth } from "@/hooks/use-require-auth";
import { apiUrl, getJson } from "../../support/api";
import { collection, makeUser } from "../../support/fixtures";
import { signIn, TOKEN } from "../../support/session";
import { server } from "../../support/server";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/",
    asPath: "/",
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
  mocks.router.asPath = "/";
  mocks.router.replace.mockClear();
});

function renderRequireAuth(enabled?: boolean) {
  return renderHook(
    (props: { enabled?: boolean }) => useRequireAuth(props.enabled),
    { initialProps: { enabled }, wrapper: AuthProvider },
  );
}

describe("useRequireAuth", () => {
  it("sends a signed-out visitor to login with the current path as next", async () => {
    mocks.router.asPath = "/channels/general?page=2";

    const { result } = renderRequireAuth();

    await waitFor(() => {
      expect(result.current.status).toBe("unauthenticated");
    });
    expect(mocks.router.replace).toHaveBeenCalledTimes(1);
    expect(mocks.router.replace).toHaveBeenCalledWith({
      pathname: "/login",
      query: { next: "/channels/general?page=2" },
    });
  });

  it("sends to plain login when the current path is not safe to return to", async () => {
    mocks.router.asPath = "//evil.example";

    const { result } = renderRequireAuth();

    await waitFor(() => {
      expect(result.current.status).toBe("unauthenticated");
    });
    expect(mocks.router.replace).toHaveBeenCalledWith("/login");
  });

  it("does not redirect when disabled", async () => {
    const { result } = renderRequireAuth(false);

    await waitFor(() => {
      expect(result.current.status).toBe("unauthenticated");
    });
    expect(mocks.router.replace).not.toHaveBeenCalled();
  });

  it("returns the session for a signed-in user without redirecting", async () => {
    const user = makeUser();
    server.use(...signIn({ user }));

    const { result } = renderRequireAuth();

    await waitFor(() => {
      expect(result.current.status).toBe("authenticated");
    });
    expect(result.current.user).toEqual(user);
    expect(result.current.token).toBe(TOKEN);
    expect(mocks.router.replace).not.toHaveBeenCalled();
  });

  it("waits for permission checks before treating the session as ready", async () => {
    let finishRoleRequest: () => void = () => undefined;
    let roleRequestStarted: () => void = () => undefined;
    const roleRequest = new Promise<void>((resolve) => {
      roleRequestStarted = resolve;
    });
    const roleResponse = new Promise<void>((resolve) => {
      finishRoleRequest = resolve;
    });
    window.localStorage.setItem("ignite.token", TOKEN);
    server.use(
      getJson("/v1/me", makeUser()),
      http.get(
        apiUrl("/v1/users/ada-lovelace/roles"),
        async () => {
          roleRequestStarted();
          await roleResponse;
          return HttpResponse.json(collection([]));
        },
      ),
      getJson(
        "/v1/users/ada-lovelace/permissions",
        collection([]),
      ),
    );

    const { result } = renderRequireAuth();

    await roleRequest;
    expect(result.current.status).toBe("loading");

    finishRoleRequest();
    await waitFor(() => {
      expect(result.current.status).toBe("authenticated");
    });
  });
});
