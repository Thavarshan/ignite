import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { threadsApi } from "@/lib/api/threads";
import { collection, makeThread } from "../../../support/fixtures";
import { apiUrl } from "../../../support/api";
import { server } from "../../../support/server";
import { capture, type CapturedRequest } from "./request-capture";

describe("threadsApi", () => {
  it("lists the threads of a channel with paging params", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/channels/general/threads"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(collection([makeThread()]));
      }),
    );

    const result = await threadsApi.listForChannel("tok", "general", {
      limit: 10,
      offset: 30,
    });

    expect(result).toEqual(collection([makeThread()]));
    expect(seen[0].query).toEqual({ limit: "10", offset: "30" });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("lists threads without a query string by default", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/channels/general/threads"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(collection([]));
      }),
    );

    await threadsApi.listForChannel("tok", "general");

    expect(seen[0].query).toEqual({});
  });

  it("gets a thread by slug", async () => {
    server.use(
      http.get(apiUrl("/v1/threads/first-thread"), () =>
        HttpResponse.json(makeThread()),
      ),
    );

    await expect(threadsApi.get("tok", "first-thread")).resolves.toEqual(
      makeThread(),
    );
  });

  it("creates a thread in a channel with a JSON body", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(apiUrl("/v1/channels/general/threads"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(makeThread({ title: "Hi" }), { status: 201 });
      }),
    );

    const result = await threadsApi.create("tok", "general", {
      title: "Hi",
      body: "Hello there.",
    });

    expect(result.title).toBe("Hi");
    expect(seen[0]).toMatchObject({
      method: "POST",
      body: { title: "Hi", body: "Hello there." },
    });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("updates a thread with a PUT body", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.put(apiUrl("/v1/threads/first-thread"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(makeThread({ body: "Edited" }));
      }),
    );

    const result = await threadsApi.update("tok", "first-thread", {
      body: "Edited",
    });

    expect(result.body).toBe("Edited");
    expect(seen[0]).toMatchObject({ method: "PUT", body: { body: "Edited" } });
  });

  it("deletes a thread by slug", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.delete(apiUrl("/v1/threads/first-thread"), async ({ request }) => {
        seen.push(await capture(request));
        return new HttpResponse(null, { status: 204 });
      }),
    );

    await expect(
      threadsApi.remove("tok", "first-thread"),
    ).resolves.toBeUndefined();
    expect(seen[0]).toMatchObject({ method: "DELETE" });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });
});
