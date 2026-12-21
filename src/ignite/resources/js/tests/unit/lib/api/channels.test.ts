import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { channelsApi } from "@/lib/api/channels";
import { ApiError } from "@/lib/api/client";
import { collection, makeChannel } from "../../../support/fixtures";
import { apiUrl, errorBody } from "../../../support/api";
import { server } from "../../../support/server";
import { capture, type CapturedRequest } from "./request-capture";

describe("channelsApi", () => {
  it("lists channels with the token and paging params", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/channels"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(collection([makeChannel()]));
      }),
    );

    const result = await channelsApi.list("tok", { limit: 5, offset: 10 });

    expect(result).toEqual(collection([makeChannel()]));
    expect(seen[0]).toMatchObject({
      method: "GET",
      query: { limit: "5", offset: "10" },
    });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("lists channels without a query string by default", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/channels"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(collection([]));
      }),
    );

    await channelsApi.list("tok");

    expect(seen[0].query).toEqual({});
  });

  it("gets a channel by slug", async () => {
    server.use(
      http.get(apiUrl("/v1/channels/general"), () =>
        HttpResponse.json(makeChannel()),
      ),
    );

    await expect(channelsApi.get("tok", "general")).resolves.toEqual(
      makeChannel(),
    );
  });

  it("creates a channel with a JSON body", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(apiUrl("/v1/channels"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(makeChannel({ name: "News" }), {
          status: 201,
        });
      }),
    );

    const result = await channelsApi.create("tok", {
      name: "News",
      description: null,
    });

    expect(result.name).toBe("News");
    expect(seen[0]).toMatchObject({
      method: "POST",
      body: { name: "News", description: null },
    });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("updates a channel with a PUT body", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.put(apiUrl("/v1/channels/general"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(makeChannel({ description: "Updated" }));
      }),
    );

    const result = await channelsApi.update("tok", "general", {
      description: "Updated",
    });

    expect(result.description).toBe("Updated");
    expect(seen[0]).toMatchObject({
      method: "PUT",
      body: { description: "Updated" },
    });
  });

  it("deletes a channel and resolves without a body", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.delete(apiUrl("/v1/channels/general"), async ({ request }) => {
        seen.push(await capture(request));
        return new HttpResponse(null, { status: 204 });
      }),
    );

    await expect(channelsApi.remove("tok", "general")).resolves.toBeUndefined();
    expect(seen[0]).toMatchObject({ method: "DELETE" });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("reports a missing channel as an ApiError", async () => {
    server.use(
      http.get(apiUrl("/v1/channels/nope"), () =>
        HttpResponse.json(errorBody("not_found", "Channel not found."), {
          status: 404,
        }),
      ),
    );

    const error = await channelsApi
      .get("tok", "nope")
      .catch((caught: unknown) => caught);

    expect(error).toBeInstanceOf(ApiError);
    expect(error).toMatchObject({ status: 404, code: "not_found" });
  });
});
