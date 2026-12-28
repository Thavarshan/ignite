import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { ticketsApi } from "@/lib/api/tickets";
import { apiUrl } from "../../../support/api";
import { server } from "../../../support/server";
import { capture, type CapturedRequest } from "./request-capture";

const ticket = {
  id: 14,
  number: 14,
  requester: { id: 2, name: "Ada Lovelace", username: "ada" },
  assigned_to: null,
  title: "Cannot sign in",
  category: "Account",
  team: null,
  source: "web",
  status: "open",
  priority: "normal",
  resolved_at: null,
  closed_at: null,
  created_at: "2026-01-02T03:04:05.000Z",
  updated_at: "2026-01-02T03:04:05.000Z",
};

describe("ticketsApi", () => {
  it("lists tickets with filters and paging", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/tickets"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json({ data: [ticket] });
      }),
    );

    await expect(
      ticketsApi.list("tok", {
        limit: 10,
        offset: 20,
        status: "open",
        priority: "high",
        search: "sign in",
      }),
    ).resolves.toEqual({ data: [ticket] });
    expect(seen[0]).toMatchObject({
      query: {
        limit: "10",
        offset: "20",
        status: "open",
        priority: "high",
        search: "sign in",
      },
      headers: { authorization: "Bearer tok" },
    });
  });

  it("creates a ticket with its opening message", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.post(apiUrl("/v1/tickets"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(ticket, { status: 201 });
      }),
    );

    await expect(
      ticketsApi.create("tok", {
        title: "Cannot sign in",
        body: "Please help me regain access.",
        category: "Account",
      }),
    ).resolves.toEqual(ticket);
    expect(seen[0]).toMatchObject({
      method: "POST",
      body: {
        title: "Cannot sign in",
        body: "Please help me regain access.",
        category: "Account",
      },
      headers: { authorization: "Bearer tok" },
    });
  });

  it("updates ticket lifecycle fields with PATCH", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.patch(apiUrl("/v1/tickets/14"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json({ ...ticket, status: "pending" });
      }),
    );

    await ticketsApi.update("tok", 14, {
      status: "pending",
      priority: "high",
    });
    expect(seen[0]).toMatchObject({
      method: "PATCH",
      body: { status: "pending", priority: "high" },
    });
  });

  it("loads and adds customer-visible conversation messages", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/tickets/14/messages"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json({ data: [] });
      }),
      http.post(apiUrl("/v1/tickets/14/messages"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(
          {
            id: 1,
            author: { id: 2, name: "Ada Lovelace", username: "ada" },
            body: "Any update?",
            is_internal: false,
            created_at: ticket.created_at,
          },
          { status: 201 },
        );
      }),
    );

    await ticketsApi.messages("tok", 14);
    await ticketsApi.addMessage("tok", 14, { body: "Any update?" });
    expect(seen.map(({ method }) => method)).toEqual(["GET", "POST"]);
    expect(seen[1].body).toEqual({ body: "Any update?" });
  });

  it("loads a ticket's status history", async () => {
    server.use(
      http.get(apiUrl("/v1/tickets/14/history"), () =>
        HttpResponse.json({ data: [] }),
      ),
    );

    await expect(ticketsApi.history("tok", 14)).resolves.toEqual({ data: [] });
  });
});
