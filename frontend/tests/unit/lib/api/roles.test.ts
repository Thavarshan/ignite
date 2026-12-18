import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { ApiError } from "@/lib/api/client";
import { rolesApi } from "@/lib/api/roles";
import {
  collection,
  makePermission,
  makeRole,
} from "../../../support/fixtures";
import { apiUrl, errorBody } from "../../../support/api";
import { server } from "../../../support/server";
import { capture, type CapturedRequest } from "./request-capture";

describe("rolesApi", () => {
  it("lists roles with paging params", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/roles"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(collection([makeRole()]));
      }),
    );

    const result = await rolesApi.list("tok", { limit: 3, offset: 6 });

    expect(result).toEqual(collection([makeRole()]));
    expect(seen[0].query).toEqual({ limit: "3", offset: "6" });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("lists roles without a query string by default", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/roles"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(collection([]));
      }),
    );

    await rolesApi.list("tok");

    expect(seen[0].query).toEqual({});
  });

  it("gets a role by id", async () => {
    server.use(
      http.get(apiUrl("/v1/roles/4"), () =>
        HttpResponse.json(makeRole({ id: 4, slug: "editor" })),
      ),
    );

    await expect(rolesApi.get("tok", 4)).resolves.toMatchObject({
      id: 4,
      slug: "editor",
    });
  });

  it("creates a role with a JSON body", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(apiUrl("/v1/roles"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(makeRole({ name: "Editor" }), { status: 201 });
      }),
    );

    const result = await rolesApi.create("tok", {
      name: "Editor",
      description: null,
    });

    expect(result.name).toBe("Editor");
    expect(seen[0]).toMatchObject({
      method: "POST",
      body: { name: "Editor", description: null },
    });
  });

  it("updates a role by id with a PUT body", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.put(apiUrl("/v1/roles/4"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(makeRole({ id: 4, description: "Edits." }));
      }),
    );

    const result = await rolesApi.update("tok", 4, { description: "Edits." });

    expect(result.description).toBe("Edits.");
    expect(seen[0]).toMatchObject({
      method: "PUT",
      body: { description: "Edits." },
    });
  });

  it("deletes a role by id", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.delete(apiUrl("/v1/roles/4"), async ({ request }) => {
        seen.push(await capture(request));
        return new HttpResponse(null, { status: 204 });
      }),
    );

    await expect(rolesApi.remove("tok", 4)).resolves.toBeUndefined();
    expect(seen[0]).toMatchObject({ method: "DELETE" });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("lists the permissions a role grants", async () => {
    server.use(
      http.get(apiUrl("/v1/roles/4/permissions"), () =>
        HttpResponse.json(collection([makePermission({ id: 9 })])),
      ),
    );

    await expect(rolesApi.permissions("tok", 4)).resolves.toEqual(
      collection([makePermission({ id: 9 })]),
    );
  });

  it("replaces the granted permissions with the given ids", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.put(apiUrl("/v1/roles/4/permissions"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(collection([makePermission({ id: 2 })]));
      }),
    );

    const result = await rolesApi.syncPermissions("tok", 4, [2, 3]);

    expect(result).toEqual(collection([makePermission({ id: 2 })]));
    expect(seen[0]).toMatchObject({
      method: "PUT",
      body: { permission_ids: [2, 3] },
    });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("reports a missing role as an ApiError", async () => {
    server.use(
      http.get(apiUrl("/v1/roles/99"), () =>
        HttpResponse.json(errorBody("not_found", "Role not found."), {
          status: 404,
        }),
      ),
    );

    const error = await rolesApi
      .get("tok", 99)
      .catch((caught: unknown) => caught);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 404, message: "Role not found." });
  });
});
