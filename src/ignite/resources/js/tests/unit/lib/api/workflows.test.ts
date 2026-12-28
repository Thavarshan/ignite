import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { workflowsApi } from "@/lib/api/workflows";
import { collection, makeRun } from "../../../support/fixtures";
import { apiUrl } from "../../../support/api";
import { server } from "../../../support/server";
import { capture, type CapturedRequest } from "./request-capture";

describe("workflowsApi", () => {
  it("lists the available models", async () => {
    const catalog = {
      default: "gpt-test",
      data: [{ id: "gpt-test", name: "GPT Test", provider: "test" }],
    };
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/models"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(catalog);
      }),
    );

    await expect(workflowsApi.models("tok")).resolves.toEqual(catalog);
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("lists workflow runs with paging params", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/workflows/runs"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(collection([makeRun()]));
      }),
    );

    const result = await workflowsApi.list("tok", { limit: 2, offset: 4 });

    expect(result).toEqual(collection([makeRun()]));
    expect(seen[0].query).toEqual({ limit: "2", offset: "4" });
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("lists workflow runs without a query string by default", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/workflows/runs"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(collection([]));
      }),
    );

    await workflowsApi.list("tok");

    expect(seen[0].query).toEqual({});
  });

  it("starts a run with the prompt, model, and idempotency key", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(apiUrl("/v1/workflows/runs"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(makeRun({ status: "queued" }), {
          status: 202,
        });
      }),
    );

    const result = await workflowsApi.start(
      "tok",
      { prompt: "Summarize Ignite", model: "gpt-test" },
      "key-123",
    );

    expect(result).toEqual(makeRun({ status: "queued" }));
    expect(seen[0]).toMatchObject({
      method: "POST",
      body: { prompt: "Summarize Ignite", model: "gpt-test" },
    });
    expect(seen[0].headers).toMatchObject({
      authorization: "Bearer tok",
      "idempotency-key": "key-123",
    });
  });

  it("starts a run with its structured context and linked ticket", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(apiUrl("/v1/workflows/runs"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(makeRun({ status: "queued", ticket_id: 14 }), {
          status: 202,
        });
      }),
    );

    await workflowsApi.start(
      "tok",
      {
        prompt: "Summarize this ticket",
        purpose: "summarize",
        input_data: { source: "ticket" },
        ticket_id: 14,
        prompt_version: "2",
      },
      "key-ticket",
    );

    expect(seen[0].body).toEqual({
      prompt: "Summarize this ticket",
      purpose: "summarize",
      input_data: { source: "ticket" },
      ticket_id: 14,
      prompt_version: "2",
    });
  });

  it("lists workflow runs associated with a ticket", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(
        apiUrl("/v1/tickets/14/workflow-runs"),
        async ({ request }) => {
          seen.push(await capture(request));
          return HttpResponse.json(collection([makeRun({ ticket_id: 14 })]));
        },
      ),
    );

    await expect(workflowsApi.forTicket("tok", 14)).resolves.toEqual(
      collection([makeRun({ ticket_id: 14 })]),
    );
    expect(seen[0].headers.authorization).toBe("Bearer tok");
  });

  it("starts a run without a model when none is chosen", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(apiUrl("/v1/workflows/runs"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(makeRun({ status: "queued" }), {
          status: 202,
        });
      }),
    );

    await workflowsApi.start("tok", { prompt: "Hi", model: null }, "key-9");

    expect(seen[0].body).toEqual({ prompt: "Hi", model: null });
  });

  it("gets a run by id", async () => {
    server.use(
      http.get(
        apiUrl("/v1/workflows/runs/11111111-1111-1111-1111-111111111111"),
        () => HttpResponse.json(makeRun()),
      ),
    );

    await expect(
      workflowsApi.get("tok", "11111111-1111-1111-1111-111111111111"),
    ).resolves.toEqual(makeRun());
  });

  it("cancels a queued run", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(
        apiUrl("/v1/workflows/runs/11111111-1111-1111-1111-111111111111/cancel"),
        async ({ request }) => {
          seen.push(await capture(request));
          return HttpResponse.json(makeRun({ status: "cancelled" }));
        },
      ),
    );

    await expect(
      workflowsApi.cancel("tok", "11111111-1111-1111-1111-111111111111"),
    ).resolves.toEqual(makeRun({ status: "cancelled" }));
    expect(seen[0]).toMatchObject({
      method: "POST",
      headers: { authorization: "Bearer tok" },
    });
  });
});
