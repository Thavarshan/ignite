import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { ApiError } from "@/lib/api/client";
import { permissionsApi } from "@/lib/api/permissions";
import {
  collection,
  makePermission,
  permissionOptions,
} from "../../../support/fixtures";
import { apiUrl, errorBody } from "../../../support/api";
import { server } from "../../../support/server";
import { capture, type CapturedRequest } from "./request-capture";

describe("permissionsApi", () => {
  it("loads the resources and actions a permission name can use", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/permissions/options"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(permissionOptions);
      }),
    );

    const result = await permissionsApi.options("tok");

    expect(result).toEqual(permissionOptions);
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("lists permissions with paging params", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/permissions"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(collection([makePermission()]));
      }),
    );

    const result = await permissionsApi.list("tok", { limit: 100 });

    expect(result).toEqual(collection([makePermission()]));
    expect(seen[0].query).toEqual({ limit: "100" });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("lists permissions without a query string by default", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/permissions"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(collection([]));
      }),
    );

    await permissionsApi.list("tok");

    expect(seen[0].query).toEqual({});
  });

  it("creates a permission with a JSON body", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(apiUrl("/v1/permissions"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(makePermission({ name: "threads:write" }), {
          status: 201,
        });
      }),
    );

    const result = await permissionsApi.create("tok", {
      name: "threads:write",
      description: "Write threads.",
    });

    expect(result.name).toBe("threads:write");
    expect(seen[0]).toMatchObject({
      method: "POST",
      body: { name: "threads:write", description: "Write threads." },
    });
  });

  it("updates a permission by id with a PUT body", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.put(apiUrl("/v1/permissions/7"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(makePermission({ id: 7, description: null }));
      }),
    );

    const result = await permissionsApi.update("tok", 7, {
      description: null,
    });

    expect(result).toMatchObject({ id: 7, description: null });
    expect(seen[0]).toMatchObject({
      method: "PUT",
      body: { description: null },
    });
  });

  it("deletes a permission by id", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.delete(apiUrl("/v1/permissions/7"), async ({ request }) => {
        seen.push(await capture(request));
        return new HttpResponse(null, { status: 204 });
      }),
    );

    await expect(permissionsApi.remove("tok", 7)).resolves.toBeUndefined();
    expect(seen[0]).toMatchObject({ method: "DELETE" });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("reports a conflict on create as an ApiError", async () => {
    server.use(
      http.post(apiUrl("/v1/permissions"), () =>
        HttpResponse.json(
          errorBody("duplicate", "Permission exists.", {
            name: ["Already used."],
          }),
          { status: 409 },
        ),
      ),
    );

    const error = await permissionsApi
      .create("tok", { name: "threads:read" })
      .catch((caught: unknown) => caught);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({
      status: 409,
      errors: { name: ["Already used."] },
    });
  });
});
