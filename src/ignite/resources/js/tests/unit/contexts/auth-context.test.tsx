import { act, renderHook, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthProvider, useAuth } from "@/contexts/auth-context";
import { ApiError, AUTH_EXPIRED_EVENT } from "@/lib/api";
import { apiUrl, errorBody, getJson } from "../../support/api";
import {
  collection,
  makePermission,
  makeRole,
  makeUser,
} from "../../support/fixtures";
import { signIn, signInAsAdmin, TOKEN } from "../../support/session";
import { server } from "../../support/server";

const STORAGE_KEY = "ignite.token";

function renderAuth() {
  return renderHook(() => useAuth(), { wrapper: AuthProvider });
}

async function renderSignedIn(options: Parameters<typeof signIn>[0] = {}) {
  server.use(...signIn(options));
  const hook = renderAuth();
  await waitFor(() => {
    expect(hook.result.current.status).toBe("authenticated");
  });
  return hook;
}

function accessHandlers(username: string) {
  return [
    getJson(`/v1/users/${username}/roles`, collection([])),
    getJson(`/v1/users/${username}/permissions`, collection([])),
  ];
}

async function flush(): Promise<void> {
  await new Promise((resolve) => setTimeout(resolve, 20));
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe("useAuth", () => {
  it("throws when used outside an AuthProvider", () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);

    expect(() => renderHook(() => useAuth())).toThrow(
      "useAuth must be used within an AuthProvider.",
    );
  });
});

describe("AuthProvider session restore", () => {
  it("is unauthenticated without a stored token and makes no request", async () => {
    let calls = 0;
    server.use(
      http.get(apiUrl("/v1/me"), () => {
        calls += 1;
        return HttpResponse.json(makeUser());
      }),
    );

    const { result } = renderAuth();

    expect(result.current.status).toBe("loading");
    await waitFor(() => {
      expect(result.current.status).toBe("unauthenticated");
    });
    expect(result.current.user).toBeNull();
    expect(result.current.token).toBeNull();
    expect(result.current.roles).toEqual([]);
    expect(calls).toBe(0);
  });

  it("restores the stored session with its roles and permissions", async () => {
    const user = makeUser({ username: "grace" });
    const { result } = await renderSignedIn({
      user,
      roles: [makeRole({ slug: "editor" })],
      permissions: [makePermission({ name: "threads:write" })],
    });

    expect(result.current.user).toEqual(user);
    expect(result.current.token).toBe(TOKEN);
    await waitFor(() => {
      expect(result.current.roles).toEqual(["editor"]);
    });
    expect(result.current.isAdmin).toBe(false);
    expect(result.current.can("threads:write")).toBe(true);
    expect(result.current.can("users:delete")).toBe(false);
  });

  it("lets an administrator do everything", async () => {
    server.use(...signInAsAdmin());
    const { result } = renderAuth();

    await waitFor(() => {
      expect(result.current.isAdmin).toBe(true);
    });
    expect(result.current.roles).toEqual(["admin"]);
    expect(result.current.can("anything:at-all")).toBe(true);
  });

  it("clears a stored token that the API rejects", async () => {
    window.localStorage.setItem(STORAGE_KEY, "stale");
    server.use(
      http.get(apiUrl("/v1/me"), () =>
        HttpResponse.json(errorBody("unauthorized", "Expired."), {
          status: 401,
        }),
      ),
    );

    const { result } = renderAuth();

    await waitFor(() => {
      expect(result.current.status).toBe("unauthenticated");
    });
    expect(result.current.user).toBeNull();
    expect(result.current.token).toBeNull();
    expect(window.localStorage.getItem(STORAGE_KEY)).toBeNull();
  });

  it("ignores expiry notifications for a different token", async () => {
    const { result } = await renderSignedIn();

    act(() => {
      window.dispatchEvent(
        new CustomEvent(AUTH_EXPIRED_EVENT, {
          detail: { token: "another-session-token" },
        }),
      );
    });

    expect(result.current.status).toBe("authenticated");
    expect(result.current.token).toBe(TOKEN);
    expect(window.localStorage.getItem(STORAGE_KEY)).toBe(TOKEN);
  });

  it("ignores malformed expiry notifications", async () => {
    const { result } = await renderSignedIn();

    act(() => {
      window.dispatchEvent(
        new CustomEvent(AUTH_EXPIRED_EVENT, { detail: { token: 42 } }),
      );
    });

    expect(result.current.status).toBe("authenticated");
    expect(window.localStorage.getItem(STORAGE_KEY)).toBe(TOKEN);
  });

  it("clears a stored token when the API cannot be reached", async () => {
    window.localStorage.setItem(STORAGE_KEY, "stale");
    server.use(http.get(apiUrl("/v1/me"), () => HttpResponse.error()));

    const { result } = renderAuth();

    await waitFor(() => {
      expect(result.current.status).toBe("unauthenticated");
    });
    expect(window.localStorage.getItem(STORAGE_KEY)).toBeNull();
  });

  it("stays signed in with no permissions when access cannot be loaded", async () => {
    server.use(...signIn({ roles: [makeRole({ slug: "admin" })] }));
    server.use(
      http.get(apiUrl("/v1/users/ada-lovelace/roles"), () =>
        HttpResponse.json(errorBody("server", "Down."), { status: 500 }),
      ),
    );

    const { result } = renderAuth();

    await waitFor(() => {
      expect(result.current.status).toBe("authenticated");
    });
    await flush();
    expect(result.current.roles).toEqual([]);
    expect(result.current.isAdmin).toBe(false);
    expect(result.current.can("threads:read")).toBe(false);
  });

  it("skips the session check when unmounted before it starts", async () => {
    window.localStorage.setItem(STORAGE_KEY, TOKEN);
    let calls = 0;
    server.use(
      http.get(apiUrl("/v1/me"), () => {
        calls += 1;
        return HttpResponse.json(makeUser());
      }),
    );

    const { unmount } = renderAuth();
    unmount();
    await flush();

    expect(calls).toBe(0);
    expect(window.localStorage.getItem(STORAGE_KEY)).toBe(TOKEN);
  });

  it("does not clear the stored token when the session check finishes after unmount", async () => {
    window.localStorage.setItem(STORAGE_KEY, TOKEN);
    let release: () => void = () => undefined;
    const gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    let requested = false;
    server.use(
      http.get(apiUrl("/v1/me"), async () => {
        requested = true;
        await gate;
        return HttpResponse.json(errorBody("unauthorized", "Expired."), {
          status: 401,
        });
      }),
    );

    const { unmount } = renderAuth();
    await waitFor(() => {
      expect(requested).toBe(true);
    });
    unmount();
    release();
    await flush();

    expect(window.localStorage.getItem(STORAGE_KEY)).toBe(TOKEN);
  });

  it("ignores a successful session check that finishes after unmount", async () => {
    window.localStorage.setItem(STORAGE_KEY, TOKEN);
    let release: () => void = () => undefined;
    const gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    let requested = false;
    server.use(
      http.get(apiUrl("/v1/me"), async () => {
        requested = true;
        await gate;
        return HttpResponse.json(makeUser());
      }),
    );

    const { unmount } = renderAuth();
    await waitFor(() => {
      expect(requested).toBe(true);
    });
    unmount();
    release();
    await flush();

    expect(window.localStorage.getItem(STORAGE_KEY)).toBe(TOKEN);
  });
});

describe("AuthProvider login and register", () => {
  it("signs in with the returned session and stores the token", async () => {
    const user = makeUser();
    const bodies: unknown[] = [];
    server.use(
      http.post(apiUrl("/v1/login"), async ({ request }) => {
        bodies.push(await request.json());
        return HttpResponse.json({
          token: "fresh-token",
          token_type: "bearer",
          expires_in: 3600,
          user,
        });
      }),
      ...accessHandlers(user.username),
    );

    const { result } = renderAuth();
    await waitFor(() => {
      expect(result.current.status).toBe("unauthenticated");
    });

    let signedIn: unknown;
    await act(async () => {
      signedIn = await result.current.login({
        email: "ada@example.com",
        password: "password123",
      });
    });

    expect(signedIn).toEqual(user);
    expect(bodies).toEqual([
      { email: "ada@example.com", password: "password123" },
    ]);
    expect(result.current.status).toBe("authenticated");
    expect(result.current.user).toEqual(user);
    expect(result.current.token).toBe("fresh-token");
    expect(window.localStorage.getItem(STORAGE_KEY)).toBe("fresh-token");
  });

  it("stays signed out and rejects when the credentials are wrong", async () => {
    server.use(
      http.post(apiUrl("/v1/login"), () =>
        HttpResponse.json(errorBody("invalid_credentials", "Wrong."), {
          status: 401,
        }),
      ),
    );

    const { result } = renderAuth();
    await waitFor(() => {
      expect(result.current.status).toBe("unauthenticated");
    });

    await act(async () => {
      await expect(
        result.current.login({ email: "ada@example.com", password: "nope" }),
      ).rejects.toMatchObject({ status: 401, code: "invalid_credentials" });
    });

    expect(result.current.status).toBe("unauthenticated");
    expect(result.current.user).toBeNull();
    expect(window.localStorage.getItem(STORAGE_KEY)).toBeNull();
  });

  it("registers a new account and signs in with the returned session", async () => {
    const user = makeUser({ name: "Grace Hopper", username: "grace" });
    const bodies: unknown[] = [];
    server.use(
      http.post(apiUrl("/v1/register"), async ({ request }) => {
        bodies.push(await request.json());
        return HttpResponse.json(
          {
            token: "register-token",
            token_type: "bearer",
            expires_in: 3600,
            user,
          },
          { status: 201 },
        );
      }),
      ...accessHandlers("grace"),
    );

    const { result } = renderAuth();
    await waitFor(() => {
      expect(result.current.status).toBe("unauthenticated");
    });

    await act(async () => {
      await result.current.register({
        name: "Grace Hopper",
        email: "grace@example.com",
        password: "password123",
      });
    });

    expect(bodies).toEqual([
      {
        name: "Grace Hopper",
        email: "grace@example.com",
        password: "password123",
      },
    ]);
    expect(result.current.status).toBe("authenticated");
    expect(result.current.user).toEqual(user);
    expect(window.localStorage.getItem(STORAGE_KEY)).toBe("register-token");
  });
});

describe("AuthProvider logout", () => {
  it("revokes the token on the API and clears the session", async () => {
    const seen: { authorization: string | null }[] = [];
    const { result } = await renderSignedIn();
    server.use(
      http.post(apiUrl("/v1/logout"), ({ request }) => {
        seen.push({ authorization: request.headers.get("Authorization") });
        return new HttpResponse(null, { status: 204 });
      }),
    );

    await act(async () => {
      await result.current.logout();
    });

    expect(seen).toEqual([{ authorization: `Bearer ${TOKEN}` }]);
    expect(result.current.status).toBe("unauthenticated");
    expect(result.current.user).toBeNull();
    expect(result.current.token).toBeNull();
    expect(window.localStorage.getItem(STORAGE_KEY)).toBeNull();
  });

  it("still signs out locally when the API call fails", async () => {
    const { result } = await renderSignedIn();
    server.use(http.post(apiUrl("/v1/logout"), () => HttpResponse.error()));

    await act(async () => {
      await result.current.logout();
    });

    expect(result.current.status).toBe("unauthenticated");
    expect(window.localStorage.getItem(STORAGE_KEY)).toBeNull();
  });

  it("does not call the API when there is no session", async () => {
    let calls = 0;
    const { result } = renderAuth();
    await waitFor(() => {
      expect(result.current.status).toBe("unauthenticated");
    });
    server.use(
      http.post(apiUrl("/v1/logout"), () => {
        calls += 1;
        return new HttpResponse(null, { status: 204 });
      }),
    );

    await act(async () => {
      await result.current.logout();
    });

    expect(calls).toBe(0);
    expect(result.current.status).toBe("unauthenticated");
  });
});

describe("AuthProvider updateProfile", () => {
  it("rejects when no one is signed in", async () => {
    const { result } = renderAuth();
    await waitFor(() => {
      expect(result.current.status).toBe("unauthenticated");
    });

    await act(async () => {
      await expect(
        result.current.updateProfile({ name: "Ada" }),
      ).rejects.toMatchObject({
        status: 401,
        code: "unauthenticated",
        message: "You must be signed in.",
      });
    });
  });

  it("saves profile changes and keeps the same session", async () => {
    const { result } = await renderSignedIn();
    const bodies: unknown[] = [];
    server.use(
      http.put(apiUrl("/v1/users/ada-lovelace"), async ({ request }) => {
        bodies.push(await request.json());
        return HttpResponse.json(makeUser({ name: "Ada King" }));
      }),
    );

    let updated: unknown;
    await act(async () => {
      updated = await result.current.updateProfile({
        name: "Ada King",
        password: null,
      });
    });

    expect(bodies).toEqual([{ name: "Ada King", password: null }]);
    expect(updated).toMatchObject({ name: "Ada King" });
    expect(result.current.user).toMatchObject({ name: "Ada King" });
    expect(result.current.token).toBe(TOKEN);
    expect(window.localStorage.getItem(STORAGE_KEY)).toBe(TOKEN);
  });

  it("signs in again with the new password and stores the new token", async () => {
    const { result } = await renderSignedIn();
    const loginBodies: unknown[] = [];
    server.use(
      http.put(apiUrl("/v1/users/ada-lovelace"), () =>
        HttpResponse.json(makeUser({ email: "ada@new.example" })),
      ),
      http.post(apiUrl("/v1/login"), async ({ request }) => {
        loginBodies.push(await request.json());
        return HttpResponse.json({
          token: "rotated-token",
          token_type: "bearer",
          expires_in: 3600,
          user: makeUser({ email: "ada@new.example" }),
        });
      }),
    );

    await act(async () => {
      await result.current.updateProfile({ password: "new-password" });
    });

    expect(loginBodies).toEqual([
      { email: "ada@new.example", password: "new-password" },
    ]);
    expect(result.current.token).toBe("rotated-token");
    expect(result.current.user).toMatchObject({ email: "ada@new.example" });
    expect(window.localStorage.getItem(STORAGE_KEY)).toBe("rotated-token");
  });

  it("signs out when the new password cannot be used to sign in", async () => {
    const { result } = await renderSignedIn();
    server.use(
      http.put(apiUrl("/v1/users/ada-lovelace"), () =>
        HttpResponse.json(makeUser()),
      ),
      http.post(apiUrl("/v1/login"), () =>
        HttpResponse.json(errorBody("invalid_credentials", "Wrong."), {
          status: 401,
        }),
      ),
    );

    await act(async () => {
      await expect(
        result.current.updateProfile({ password: "new-password" }),
      ).rejects.toMatchObject({ status: 401 });
    });

    expect(result.current.status).toBe("unauthenticated");
    expect(result.current.user).toBeNull();
    expect(window.localStorage.getItem(STORAGE_KEY)).toBeNull();
  });

  it("keeps the current session when the update is refused", async () => {
    const { result } = await renderSignedIn();
    server.use(
      http.put(apiUrl("/v1/users/ada-lovelace"), () =>
        HttpResponse.json(
          errorBody("validation_failed", "Invalid.", {
            email: ["Already used."],
          }),
          { status: 422 },
        ),
      ),
    );

    await act(async () => {
      await expect(
        result.current.updateProfile({ email: "taken@example.com" }),
      ).rejects.toBeInstanceOf(ApiError);
    });

    expect(result.current.status).toBe("authenticated");
    expect(result.current.user).toEqual(makeUser());
    expect(window.localStorage.getItem(STORAGE_KEY)).toBe(TOKEN);
  });
});

describe("AuthProvider deleteAccount", () => {
  it("rejects when no one is signed in", async () => {
    const { result } = renderAuth();
    await waitFor(() => {
      expect(result.current.status).toBe("unauthenticated");
    });

    await act(async () => {
      await expect(result.current.deleteAccount()).rejects.toMatchObject({
        status: 401,
        code: "unauthenticated",
      });
    });
  });

  it("deletes the account and signs out", async () => {
    const { result } = await renderSignedIn();
    const seen: { method: string; authorization: string | null }[] = [];
    server.use(
      http.delete(apiUrl("/v1/users/ada-lovelace"), ({ request }) => {
        seen.push({
          method: request.method,
          authorization: request.headers.get("Authorization"),
        });
        return new HttpResponse(null, { status: 204 });
      }),
    );

    await act(async () => {
      await result.current.deleteAccount();
    });

    expect(seen).toEqual([
      { method: "DELETE", authorization: `Bearer ${TOKEN}` },
    ]);
    expect(result.current.status).toBe("unauthenticated");
    expect(result.current.user).toBeNull();
    expect(window.localStorage.getItem(STORAGE_KEY)).toBeNull();
  });

  it("keeps the session when the account cannot be deleted", async () => {
    const { result } = await renderSignedIn();
    server.use(
      http.delete(apiUrl("/v1/users/ada-lovelace"), () =>
        HttpResponse.json(errorBody("forbidden", "Not allowed."), {
          status: 403,
        }),
      ),
    );

    await act(async () => {
      await expect(result.current.deleteAccount()).rejects.toMatchObject({
        status: 403,
      });
    });

    expect(result.current.status).toBe("authenticated");
    expect(result.current.user).toEqual(makeUser());
    expect(window.localStorage.getItem(STORAGE_KEY)).toBe(TOKEN);
  });
});
