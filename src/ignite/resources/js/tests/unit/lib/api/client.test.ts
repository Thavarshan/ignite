import { http, HttpResponse } from "msw";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, apiRequest, withQuery } from "@/lib/api/client";
import { apiUrl } from "../../../support/api";
import { server } from "../../../support/server";
import { capture, type CapturedRequest } from "./request-capture";

async function catchError(promise: Promise<unknown>): Promise<unknown> {
  return promise.then(
    () => {
      throw new Error("Expected the request to fail.");
    },
    (error: unknown) => error,
  );
}

afterEach(() => {
  vi.unstubAllEnvs();
  vi.resetModules();
  vi.restoreAllMocks();
});

describe("withQuery", () => {
  it("returns the path unchanged when there are no params", () => {
    expect(withQuery("/v1/channels")).toBe("/v1/channels");
    expect(withQuery("/v1/channels", {})).toBe("/v1/channels");
  });

  it("encodes params and keeps zero values", () => {
    expect(
      withQuery("/v1/channels", { limit: 10, offset: 0, q: "a b&c" }),
    ).toBe("/v1/channels?limit=10&offset=0&q=a+b%26c");
  });

  it("leaves out params whose value is undefined", () => {
    expect(withQuery("/v1/channels", { limit: undefined, offset: 5 })).toBe(
      "/v1/channels?offset=5",
    );
    expect(withQuery("/v1/channels", { limit: undefined })).toBe(
      "/v1/channels",
    );
  });
});

describe("ApiError", () => {
  it("carries the status, code, message, and field errors", () => {
    const error = new ApiError(422, "invalid", "Bad input.", {
      name: ["Required."],
    });

    expect(error).toBeInstanceOf(Error);
    expect(error.name).toBe("ApiError");
    expect(error.message).toBe("Bad input.");
    expect(error.status).toBe(422);
    expect(error.code).toBe("invalid");
    expect(error.errors).toEqual({ name: ["Required."] });
  });

  it("leaves field errors undefined when none are given", () => {
    expect(new ApiError(500, "boom", "Boom.").errors).toBeUndefined();
  });
});

describe("apiRequest", () => {
  it("sends a GET request with JSON headers and returns the body", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/ping"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json({ ok: true });
      }),
    );

    const result = await apiRequest<{ ok: boolean }>("/v1/ping");

    expect(result).toEqual({ ok: true });
    expect(seen).toHaveLength(1);
    expect(seen[0].method).toBe("GET");
    expect(seen[0].headers.accept).toBe("application/json");
    expect(seen[0].headers).not.toHaveProperty("authorization");
    expect(seen[0].headers).not.toHaveProperty("content-type");
    expect(seen[0].body).toBeUndefined();
  });

  it("sends the bearer token and JSON body for a POST", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(apiUrl("/v1/things"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json({ id: 7 }, { status: 201 });
      }),
    );

    const result = await apiRequest<{ id: number }>("/v1/things", {
      method: "POST",
      token: "secret",
      body: { name: "Widget" },
    });

    expect(result).toEqual({ id: 7 });
    expect(seen[0].method).toBe("POST");
    expect(seen[0].headers.authorization).toBe("Bearer secret");
    expect(seen[0].headers["content-type"]).toBe("application/json");
    expect(seen[0].body).toEqual({ name: "Widget" });
  });

  it("sends a null body as JSON", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.put(apiUrl("/v1/nothing"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json({});
      }),
    );

    await apiRequest("/v1/nothing", { method: "PUT", body: null });

    expect(seen[0].headers["content-type"]).toBe("application/json");
    expect(seen[0].body).toBeNull();
  });

  it("omits the Authorization header when the token is null", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/ping"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json({});
      }),
    );

    await apiRequest("/v1/ping", { token: null });

    expect(seen[0].headers).not.toHaveProperty("authorization");
  });

  it("adds extra headers to the request", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(apiUrl("/v1/runs"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json({});
      }),
    );

    await apiRequest("/v1/runs", {
      method: "POST",
      body: {},
      headers: { "Idempotency-Key": "key-1" },
    });

    expect(seen[0].headers["idempotency-key"]).toBe("key-1");
  });

  it("resolves to undefined for an empty success body", async () => {
    server.use(
      http.delete(
        apiUrl("/v1/things/1"),
        () => new HttpResponse(null, { status: 204 }),
      ),
    );

    await expect(
      apiRequest("/v1/things/1", { method: "DELETE" }),
    ).resolves.toBeUndefined();
  });

  it("resolves to undefined for a success body that is not JSON", async () => {
    server.use(
      http.get(apiUrl("/v1/text"), () => HttpResponse.text("plain words")),
    );

    await expect(apiRequest("/v1/text")).resolves.toBeUndefined();
  });

  it("throws an ApiError with the code, message, and field errors", async () => {
    server.use(
      http.post(apiUrl("/v1/things"), () =>
        HttpResponse.json(
          {
            code: "validation_failed",
            message: "Check the form.",
            errors: { name: ["Required.", "Too short."], email: [42] },
          },
          { status: 422 },
        ),
      ),
    );

    const error = await catchError(
      apiRequest("/v1/things", { method: "POST", body: {} }),
    );

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({
      status: 422,
      code: "validation_failed",
      message: "Check the form.",
      errors: { name: ["Required.", "Too short."] },
    });
  });

  it("drops field errors that are not string lists", async () => {
    server.use(
      http.post(apiUrl("/v1/things"), () =>
        HttpResponse.json(
          {
            code: "invalid",
            message: "Nope.",
            errors: { name: "oops", age: [], email: [1, 2] },
          },
          { status: 400 },
        ),
      ),
    );

    const error = await catchError(
      apiRequest("/v1/things", { method: "POST", body: {} }),
    );

    expect(error).toMatchObject({ code: "invalid", message: "Nope." });
    expect(error).toHaveProperty("errors", undefined);
  });

  it("keeps only the string messages of a field", async () => {
    server.use(
      http.post(apiUrl("/v1/things"), () =>
        HttpResponse.json(
          { code: "invalid", message: "Nope.", errors: { name: ["Bad", 3] } },
          { status: 400 },
        ),
      ),
    );

    const error = await catchError(
      apiRequest("/v1/things", { method: "POST", body: {} }),
    );

    expect(error).toMatchObject({ errors: { name: ["Bad"] } });
  });

  it("uses the status text and a generic code when the body is missing", async () => {
    server.use(
      http.get(apiUrl("/v1/things"), () =>
        HttpResponse.text("", { status: 500, statusText: "Server Exploded" }),
      ),
    );

    const error = await catchError(apiRequest("/v1/things"));

    expect(error).toMatchObject({
      status: 500,
      code: "http_error",
      message: "Server Exploded",
    });
  });

  it("uses a generic message when there is no status text", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response("", { status: 503, statusText: "" }),
    );

    const error = await catchError(apiRequest("/v1/things"));

    expect(error).toMatchObject({
      status: 503,
      code: "http_error",
      message: "Request failed.",
    });
  });

  it("uses the status text for an error page that is not JSON", async () => {
    server.use(
      http.get(apiUrl("/v1/things"), () =>
        HttpResponse.text("<html>gateway</html>", {
          status: 502,
          statusText: "Bad Gateway",
        }),
      ),
    );

    const error = await catchError(apiRequest("/v1/things"));

    expect(error).toMatchObject({
      status: 502,
      code: "http_error",
      message: "Bad Gateway",
      errors: undefined,
    });
  });

  it("ignores a JSON error body that is not an object", async () => {
    server.use(
      http.get(apiUrl("/v1/things"), () =>
        HttpResponse.json(["nope"], { status: 400, statusText: "Bad" }),
      ),
    );

    const error = await catchError(apiRequest("/v1/things"));

    expect(error).toMatchObject({
      status: 400,
      code: "http_error",
      message: "Bad",
    });
  });

  it("ignores a code or message that is not a string", async () => {
    server.use(
      http.get(apiUrl("/v1/things"), () =>
        HttpResponse.json(
          { code: 12, message: { text: "no" } },
          { status: 409, statusText: "Conflict" },
        ),
      ),
    );

    const error = await catchError(apiRequest("/v1/things"));

    expect(error).toMatchObject({
      status: 409,
      code: "http_error",
      message: "Conflict",
    });
  });

  it("throws a network_error when the API cannot be reached", async () => {
    server.use(http.get(apiUrl("/v1/things"), () => HttpResponse.error()));

    const error = await catchError(apiRequest("/v1/things"));

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({
      status: 0,
      code: "network_error",
      message:
        "Unable to reach the API. Make sure the server is running and try again.",
    });
  });

  it("rethrows an abort instead of wrapping it", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValueOnce(
      new DOMException("The operation was aborted.", "AbortError"),
    );

    const error = await catchError(
      apiRequest("/v1/slow", { signal: new AbortController().signal }),
    );

    expect(error).not.toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ name: "AbortError" });
  });

  it("trims trailing slashes from the configured base URL", async () => {
    vi.stubEnv("VITE_API_URL", "http://api.test///");
    vi.resetModules();
    const { apiRequest: request } = await import("@/lib/api/client");
    server.use(
      http.get(apiUrl("/v1/ping"), () => HttpResponse.json({ pong: true })),
    );

    await expect(request<{ pong: boolean }>("/v1/ping")).resolves.toEqual({
      pong: true,
    });
  });

  it("falls back to the local API when no base URL is configured", async () => {
    vi.stubEnv("VITE_API_URL", "   ");
    vi.resetModules();
    const { apiRequest: request } = await import("@/lib/api/client");
    server.use(
      http.get("http://127.0.0.1:8000/v1/ping", () =>
        HttpResponse.json({ local: true }),
      ),
    );

    await expect(request<{ local: boolean }>("/v1/ping")).resolves.toEqual({
      local: true,
    });
  });

  it("falls back to the local API when the base URL is unset", async () => {
    vi.stubEnv("VITE_API_URL", undefined);
    vi.resetModules();
    const { apiRequest: request } = await import("@/lib/api/client");
    server.use(
      http.get("http://127.0.0.1:8000/v1/ping", () =>
        HttpResponse.json({ local: true }),
      ),
    );

    await expect(request<{ local: boolean }>("/v1/ping")).resolves.toEqual({
      local: true,
    });
  });

  it("uses same-origin URLs for production builds without a base URL", async () => {
    vi.stubEnv("VITE_API_URL", undefined);
    vi.stubEnv("DEV", false);
    vi.resetModules();
    const { apiRequest: request } = await import("@/lib/api/client");
    const fetchSpy = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ sameOrigin: true }), { status: 200 }),
      );

    await expect(
      request<{ sameOrigin: boolean }>("/v1/ping"),
    ).resolves.toEqual({ sameOrigin: true });
    expect(fetchSpy).toHaveBeenCalledWith("/v1/ping", expect.any(Object));
  });
});
