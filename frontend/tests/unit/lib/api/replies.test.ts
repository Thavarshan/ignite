import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { repliesApi } from "@/lib/api/replies";
import { collection, makeReply } from "../../../support/fixtures";
import { apiUrl } from "../../../support/api";
import { server } from "../../../support/server";
import { capture, type CapturedRequest } from "./request-capture";

describe("repliesApi", () => {
  it("lists the replies of a thread with paging params", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(
        apiUrl("/v1/threads/first-thread/replies"),
        async ({ request }) => {
          seen.push(await capture(request));
          return HttpResponse.json(collection([makeReply()]));
        },
      ),
    );

    const result = await repliesApi.listForThread("tok", "first-thread", {
      limit: 20,
      offset: 0,
    });

    expect(result).toEqual(collection([makeReply()]));
    expect(seen[0].query).toEqual({ limit: "20", offset: "0" });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("lists replies without a query string by default", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(
        apiUrl("/v1/threads/first-thread/replies"),
        async ({ request }) => {
          seen.push(await capture(request));
          return HttpResponse.json(collection([]));
        },
      ),
    );

    await repliesApi.listForThread("tok", "first-thread");

    expect(seen[0].query).toEqual({});
  });

  it("creates a reply with the body wrapped in an object", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(
        apiUrl("/v1/threads/first-thread/replies"),
        async ({ request }) => {
          seen.push(await capture(request));
          return HttpResponse.json(makeReply({ body: "Thanks!" }), {
            status: 201,
          });
        },
      ),
    );

    const result = await repliesApi.create("tok", "first-thread", "Thanks!");

    expect(result.body).toBe("Thanks!");
    expect(seen[0]).toMatchObject({
      method: "POST",
      body: { body: "Thanks!" },
    });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("updates a reply by id", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.put(apiUrl("/v1/replies/5"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(makeReply({ id: 5, body: "Edited" }));
      }),
    );

    const result = await repliesApi.update("tok", 5, "Edited");

    expect(result).toMatchObject({ id: 5, body: "Edited" });
    expect(seen[0]).toMatchObject({ method: "PUT", body: { body: "Edited" } });
  });

  it("deletes a reply by id", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.delete(apiUrl("/v1/replies/5"), async ({ request }) => {
        seen.push(await capture(request));
        return new HttpResponse(null, { status: 204 });
      }),
    );

    await expect(repliesApi.remove("tok", 5)).resolves.toBeUndefined();
    expect(seen[0]).toMatchObject({ method: "DELETE" });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });
});
