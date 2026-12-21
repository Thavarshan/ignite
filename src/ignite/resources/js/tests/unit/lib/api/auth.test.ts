import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { ApiError } from "@/lib/api/client";
import { authApi } from "@/lib/api/auth";
import { makeUser } from "../../../support/fixtures";
import { apiUrl, errorBody } from "../../../support/api";
import { server } from "../../../support/server";
import { capture, type CapturedRequest } from "./request-capture";

const authResponse = {
  token: "new-token",
  token_type: "bearer",
  expires_in: 3600,
  user: makeUser(),
};

describe("authApi", () => {
  it("registers a user with a JSON body and returns the session", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(apiUrl("/v1/register"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(authResponse, { status: 201 });
      }),
    );

    const result = await authApi.register({
      name: "Ada",
      email: "ada@example.com",
      password: "secret-pass",
    });

    expect(result).toEqual(authResponse);
    expect(seen[0]).toMatchObject({
      method: "POST",
      body: { name: "Ada", email: "ada@example.com", password: "secret-pass" },
    });
    expect(seen[0].headers).not.toHaveProperty("authorization");
  });

  it("rejects registration with field errors from the API", async () => {
    server.use(
      http.post(apiUrl("/v1/register"), () =>
        HttpResponse.json(
          errorBody("email_already_registered", "Email is taken.", {
            email: ["Email is taken."],
          }),
          { status: 409 },
        ),
      ),
    );

    const error = await authApi
      .register({ name: "Ada", email: "ada@example.com", password: "x" })
      .catch((caught: unknown) => caught);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({
      status: 409,
      code: "email_already_registered",
      errors: { email: ["Email is taken."] },
    });
  });

  it("logs in with credentials and returns the session", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(apiUrl("/v1/login"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(authResponse);
      }),
    );

    const result = await authApi.login({
      email: "ada@example.com",
      password: "secret-pass",
    });

    expect(result).toEqual(authResponse);
    expect(seen[0].body).toEqual({
      email: "ada@example.com",
      password: "secret-pass",
    });
  });

  it("reports rejected credentials as an ApiError", async () => {
    server.use(
      http.post(apiUrl("/v1/login"), () =>
        HttpResponse.json(errorBody("invalid_credentials", "Wrong password."), {
          status: 401,
        }),
      ),
    );

    const error = await authApi
      .login({ email: "ada@example.com", password: "nope" })
      .catch((caught: unknown) => caught);

    expect(error).toMatchObject({
      status: 401,
      code: "invalid_credentials",
      message: "Wrong password.",
    });
  });

  it("fetches the current user with the bearer token", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/me"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(makeUser());
      }),
    );

    await expect(authApi.me("abc")).resolves.toEqual(makeUser());
    expect(seen[0].headers.authorization).toBe("Bearer abc");
  });

  it("logs out with the bearer token and resolves without a body", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(apiUrl("/v1/logout"), async ({ request }) => {
        seen.push(await capture(request));
        return new HttpResponse(null, { status: 204 });
      }),
    );

    await expect(authApi.logout("abc")).resolves.toBeUndefined();
    expect(seen[0]).toMatchObject({ method: "POST" });
    expect(seen[0].headers.authorization).toBe("Bearer abc");
  });

  it("sets a password with the invitation token", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(apiUrl("/v1/password/setup"), async ({ request }) => {
        seen.push(await capture(request));
        return new HttpResponse(null, { status: 204 });
      }),
    );

    await expect(
      authApi.setPassword({ token: "link-token", password: "password123" }),
    ).resolves.toBeUndefined();
    expect(seen[0]).toMatchObject({
      method: "POST",
      body: { token: "link-token", password: "password123" },
    });
  });

  it("reports an expired invitation as an ApiError", async () => {
    server.use(
      http.post(apiUrl("/v1/password/setup"), () =>
        HttpResponse.json(
          errorBody(
            "invalid_setup_token",
            "This password link is invalid or has expired.",
          ),
          { status: 422 },
        ),
      ),
    );

    const error = await authApi
      .setPassword({ token: "old", password: "password123" })
      .catch((caught: unknown) => caught);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).code).toBe("invalid_setup_token");
  });
});
