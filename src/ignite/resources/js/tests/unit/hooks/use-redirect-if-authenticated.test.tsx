import { renderHook, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AuthProvider } from "@/contexts/auth-context";
import { useRedirectIfAuthenticated } from "@/hooks/use-redirect-if-authenticated";
import { signIn } from "../../support/session";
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
  mocks.router.replace.mockClear();
});

function renderRedirect(target: string | null) {
  return renderHook(
    (props: { target: string | null }) =>
      useRedirectIfAuthenticated(props.target),
    { initialProps: { target }, wrapper: AuthProvider },
  );
}

describe("useRedirectIfAuthenticated", () => {
  it("reports loading first and does not redirect a signed-out visitor", async () => {
    const { result } = renderRedirect("/dashboard");

    expect(result.current).toBe("loading");
    await waitFor(() => {
      expect(result.current).toBe("unauthenticated");
    });
    expect(mocks.router.replace).not.toHaveBeenCalled();
  });

  it("redirects a signed-in user to the target", async () => {
    server.use(...signIn());

    const { result } = renderRedirect("/dashboard");

    await waitFor(() => {
      expect(result.current).toBe("authenticated");
    });
    expect(mocks.router.replace).toHaveBeenCalledWith("/dashboard");
  });

  it("does not redirect when there is no target", async () => {
    server.use(...signIn());

    const { result } = renderRedirect(null);

    await waitFor(() => {
      expect(result.current).toBe("authenticated");
    });
    expect(mocks.router.replace).not.toHaveBeenCalled();
  });
});
