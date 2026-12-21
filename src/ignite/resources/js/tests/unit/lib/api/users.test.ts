import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { usersApi } from "@/lib/api/users";
import { ApiError } from "@/lib/api/client";
import {
  collection,
  makePermission,
  makeRole,
  makeUser,
} from "../../../support/fixtures";
import { apiUrl, errorBody } from "../../../support/api";
import { server } from "../../../support/server";
import { capture, type CapturedRequest } from "./request-capture";

describe("usersApi", () => {
  it("lists users with paging params", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/users"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(collection([makeUser()]));
      }),
    );

    const result = await usersApi.list("tok", { limit: 50, offset: 0 });

    expect(result).toEqual(collection([makeUser()]));
    expect(seen[0].query).toEqual({ limit: "50", offset: "0" });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("lists users without a query string by default", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/users"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(collection([]));
      }),
    );

    await usersApi.list("tok");

    expect(seen[0].query).toEqual({});
  });

  it("creates a user with a POST body and returns it", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(apiUrl("/v1/users"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(makeUser({ username: "grace-hopper" }), {
          status: 201,
        });
      }),
    );

    const created = await usersApi.create("tok", {
      name: "Grace Hopper",
      email: "grace@example.com",
    });

    expect(created).toEqual(makeUser({ username: "grace-hopper" }));
    expect(seen[0]).toMatchObject({
      method: "POST",
      body: {
        name: "Grace Hopper",
        email: "grace@example.com",
      },
    });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("resends an invitation to a user by username", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(
        apiUrl("/v1/users/ada-lovelace/invitation"),
        async ({ request }) => {
          seen.push(await capture(request));
          return new HttpResponse(null, { status: 204 });
        },
      ),
    );

    await expect(
      usersApi.resendInvitation("tok", "ada-lovelace"),
    ).resolves.toBeUndefined();
    expect(seen[0]).toMatchObject({ method: "POST" });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("gets a public profile by username", async () => {
    server.use(
      http.get(apiUrl("/v1/users/ada-lovelace"), () =>
        HttpResponse.json({
          name: "Ada Lovelace",
          username: "ada-lovelace",
          created_at: "2026-01-02T03:04:05.000Z",
        }),
      ),
    );

    await expect(usersApi.get("tok", "ada-lovelace")).resolves.toEqual({
      name: "Ada Lovelace",
      username: "ada-lovelace",
      created_at: "2026-01-02T03:04:05.000Z",
    });
  });

  it("updates a user with a PUT body", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.put(apiUrl("/v1/users/ada-lovelace"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(makeUser({ name: "Ada King" }));
      }),
    );

    const result = await usersApi.update("tok", "ada-lovelace", {
      name: "Ada King",
      email: null,
      password: null,
    });

    expect(result.name).toBe("Ada King");
    expect(seen[0]).toMatchObject({
      method: "PUT",
      body: { name: "Ada King", email: null, password: null },
    });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("deletes a user by username", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.delete(apiUrl("/v1/users/ada-lovelace"), async ({ request }) => {
        seen.push(await capture(request));
        return new HttpResponse(null, { status: 204 });
      }),
    );

    await expect(
      usersApi.remove("tok", "ada-lovelace"),
    ).resolves.toBeUndefined();
    expect(seen[0]).toMatchObject({ method: "DELETE" });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("lists the roles of a user", async () => {
    server.use(
      http.get(apiUrl("/v1/users/ada-lovelace/roles"), () =>
        HttpResponse.json(collection([makeRole()])),
      ),
    );

    await expect(usersApi.roles("tok", "ada-lovelace")).resolves.toEqual(
      collection([makeRole()]),
    );
  });

  it("replaces the roles of a user with the given ids", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.put(apiUrl("/v1/users/ada-lovelace/roles"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(collection([makeRole({ id: 3 })]));
      }),
    );

    const result = await usersApi.syncRoles("tok", "ada-lovelace", [3, 4]);

    expect(result).toEqual(collection([makeRole({ id: 3 })]));
    expect(seen[0]).toMatchObject({
      method: "PUT",
      body: { role_ids: [3, 4] },
    });
  });

  it("lists the permissions a user holds", async () => {
    server.use(
      http.get(apiUrl("/v1/users/ada-lovelace/permissions"), () =>
        HttpResponse.json(collection([makePermission()])),
      ),
    );

    await expect(usersApi.permissions("tok", "ada-lovelace")).resolves.toEqual(
      collection([makePermission()]),
    );
  });

  it("reports a forbidden update as an ApiError", async () => {
    server.use(
      http.put(apiUrl("/v1/users/ada-lovelace"), () =>
        HttpResponse.json(errorBody("forbidden", "Not allowed."), {
          status: 403,
        }),
      ),
    );

    const error = await usersApi
      .update("tok", "ada-lovelace", { name: "Ada" })
      .catch((caught: unknown) => caught);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 403, code: "forbidden" });
  });
});
