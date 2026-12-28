import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import TicketPage from "@/pages/tickets/[ticketId]";
import TicketsPage from "@/pages/tickets";
import { apiUrl, errorBody, getJson } from "../../support/api";
import { collection, makePermission, makeRole } from "../../support/fixtures";
import { server } from "../../support/server";
import { signIn, signInAsAdmin } from "../../support/session";
import { readBody, renderPage } from "./helpers/render-page";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/tickets",
    asPath: "/tickets",
    isReady: true,
    query: {},
    push: vi.fn(() => Promise.resolve(true)),
    replace: vi.fn(() => Promise.resolve(true)),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

const ticket = {
  id: 14,
  number: 14,
  requester: { id: 1, name: "Ada Lovelace", username: "ada-lovelace" },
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

function signInWithTicketPermissions() {
  return signIn({
    permissions: ["tickets:read", "tickets:create"].map((name) =>
      makePermission({ name }),
    ),
  });
}

describe("support ticket pages", () => {
  beforeEach(() => {
    mocks.router.pathname = "/tickets";
    mocks.router.asPath = "/tickets";
    mocks.router.query = {};
    mocks.router.push.mockClear();
    mocks.router.replace.mockClear();
  });

  it("lists tickets and opens a new ticket", async () => {
    server.use(
      ...signInWithTicketPermissions(),
      getJson("/v1/tickets", collection([ticket])),
      http.post(apiUrl("/v1/tickets"), () =>
        HttpResponse.json(ticket, { status: 201 }),
      ),
    );
    renderPage(<TicketsPage />);

    expect(await screen.findByText(/#14 · Cannot sign in/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "New ticket" }));
    await userEvent.type(screen.getByLabelText("Subject"), "Cannot sign in");
    await userEvent.type(screen.getByLabelText("Message"), "Please help.");
    await userEvent.click(screen.getByRole("button", { name: "Create ticket" }));

    await waitFor(() => {
      expect(mocks.router.push).toHaveBeenCalledWith("/tickets/14");
    });
  });

  it("does not request the list without read permission", async () => {
    const listed = vi.fn();
    server.use(
      ...signIn({
        permissions: [makePermission({ name: "tickets:create" })],
      }),
      http.get(apiUrl("/v1/tickets"), () => {
        listed();
        return HttpResponse.json(collection([]));
      }),
    );
    renderPage(<TicketsPage />);

    await screen.findByText("You do not have access to this page");
    expect(listed).not.toHaveBeenCalled();
    expect(
      await screen.findByRole("button", { name: "New ticket" }),
    ).toBeInTheDocument();
  });

  it("lets an authorized agent claim an unassigned ticket", async () => {
    mocks.router.pathname = "/tickets/[ticketId]";
    mocks.router.asPath = "/tickets/14";
    mocks.router.query = { ticketId: "14" };
    const bodies: unknown[] = [];
    server.use(
      ...signIn({
        roles: [makeRole({ slug: "agent" })],
        permissions: ["tickets:read", "tickets:update"].map((name) =>
          makePermission({ name }),
        ),
      }),
      getJson("/v1/tickets/14", ticket),
      getJson("/v1/tickets/14/messages", collection([])),
      getJson("/v1/tickets/14/history", collection([])),
      getJson("/v1/tickets/14/workflow-runs", collection([])),
      http.patch(apiUrl("/v1/tickets/14"), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json({
          ...ticket,
          assigned_to: {
            id: 1,
            name: "Ada Lovelace",
            username: "ada-lovelace",
          },
        });
      }),
    );
    renderPage(<TicketPage />);

    await userEvent.click(
      await screen.findByRole("button", { name: "Claim ticket" }),
    );

    await waitFor(() => {
      expect(bodies).toEqual([{ assigned_to_id: 1 }]);
    });
    expect(await screen.findByText("Ticket assigned to you")).toBeVisible();
  });

  it("lets a read-authorized agent claim without ticket-update permission", async () => {
    mocks.router.pathname = "/tickets/[ticketId]";
    mocks.router.asPath = "/tickets/14";
    mocks.router.query = { ticketId: "14" };
    server.use(
      ...signIn({
        roles: [makeRole({ slug: "agent" })],
        permissions: [makePermission({ name: "tickets:read" })],
      }),
      getJson("/v1/tickets/14", ticket),
      getJson("/v1/tickets/14/messages", collection([])),
      getJson("/v1/tickets/14/history", collection([])),
      http.patch(apiUrl("/v1/tickets/14"), () => HttpResponse.json(ticket)),
    );
    renderPage(<TicketPage />);

    expect(
      await screen.findByRole("button", { name: "Claim ticket" }),
    ).toBeVisible();
    expect(
      screen.queryByRole("button", { name: "Save changes" }),
    ).not.toBeInTheDocument();
  });

  it("does not offer customer replies to a non-agent with update-only access", async () => {
    mocks.router.pathname = "/tickets/[ticketId]";
    mocks.router.asPath = "/tickets/14";
    mocks.router.query = { ticketId: "14" };
    server.use(
      ...signIn({
        permissions: [
          makePermission({ name: "tickets:read" }),
          makePermission({ name: "tickets:update" }),
        ],
      }),
      getJson("/v1/tickets/14", ticket),
      getJson("/v1/tickets/14/messages", collection([])),
      getJson("/v1/tickets/14/history", collection([])),
    );
    renderPage(<TicketPage />);

    await screen.findByRole("heading", { name: "Cannot sign in" });
    await waitFor(() => {
      expect(screen.queryByLabelText("Write a reply")).not.toBeInTheDocument();
    });
    expect(screen.queryByLabelText("Write a reply")).not.toBeInTheDocument();
    expect(
      screen.queryByLabelText("Write an internal note"),
    ).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Save changes" })).toBeNull();
  });

  it("does not request a ticket without tickets:read", async () => {
    mocks.router.pathname = "/tickets/[ticketId]";
    mocks.router.asPath = "/tickets/14";
    mocks.router.query = { ticketId: "14" };
    const requested = vi.fn();
    server.use(
      ...signIn(),
      http.get(apiUrl("/v1/tickets/14"), () => {
        requested();
        return HttpResponse.json(ticket);
      }),
      http.get(apiUrl("/v1/tickets/14/messages"), () => {
        requested();
        return HttpResponse.json(collection([]));
      }),
      http.get(apiUrl("/v1/tickets/14/history"), () => {
        requested();
        return HttpResponse.json(collection([]));
      }),
    );
    renderPage(<TicketPage />);

    expect(
      await screen.findByText("You do not have access to this page"),
    ).toBeVisible();
    await screen.findByText("AL");
    expect(requested).not.toHaveBeenCalled();
  });

  it("lets an administrator claim an unassigned ticket", async () => {
    mocks.router.pathname = "/tickets/[ticketId]";
    mocks.router.asPath = "/tickets/14";
    mocks.router.query = { ticketId: "14" };
    const bodies: unknown[] = [];
    server.use(
      ...signInAsAdmin(),
      getJson("/v1/tickets/14", ticket),
      getJson("/v1/tickets/14/messages", collection([])),
      getJson("/v1/tickets/14/history", collection([])),
      getJson("/v1/tickets/14/workflow-runs", collection([])),
      http.patch(apiUrl("/v1/tickets/14"), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json({
          ...ticket,
          assigned_to: {
            id: 1,
            name: "Ada Lovelace",
            username: "ada-lovelace",
          },
        });
      }),
    );
    renderPage(<TicketPage />);

    await userEvent.click(
      await screen.findByRole("button", { name: "Claim ticket" }),
    );

    await waitFor(() => {
      expect(bodies).toEqual([{ assigned_to_id: 1 }]);
    });
  });

  it("lets authorized staff add an internal note", async () => {
    mocks.router.pathname = "/tickets/[ticketId]";
    mocks.router.asPath = "/tickets/14";
    mocks.router.query = { ticketId: "14" };
    const bodies: unknown[] = [];
    server.use(
      ...signIn({
        roles: [makeRole({ slug: "agent" })],
        permissions: ["tickets:read", "ticket_notes:create"].map((name) =>
          makePermission({ name }),
        ),
      }),
      getJson("/v1/tickets/14", ticket),
      getJson("/v1/tickets/14/messages", collection([])),
      getJson("/v1/tickets/14/history", collection([])),
      http.post(apiUrl("/v1/tickets/14/messages"), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json(
          {
            id: 5,
            author: { id: 1, name: "Ada Lovelace", username: "ada-lovelace" },
            body: "Check account history first.",
            is_internal: true,
            created_at: ticket.updated_at,
          },
          { status: 201 },
        );
      }),
    );
    renderPage(<TicketPage />);

    await userEvent.type(
      await screen.findByLabelText("Write an internal note"),
      "Check account history first.",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Add internal note" }),
    );

    await waitFor(() => {
      expect(bodies).toEqual([
        { body: "Check account history first.", is_internal: true },
      ]);
    });
  });

  it("shows ticket-linked workflow metadata to viewers with workflow access", async () => {
    mocks.router.pathname = "/tickets/[ticketId]";
    mocks.router.asPath = "/tickets/14";
    mocks.router.query = { ticketId: "14" };
    server.use(
      ...signIn({
        permissions: ["tickets:read", "workflows:read"].map((name) =>
          makePermission({ name }),
        ),
      }),
      getJson("/v1/tickets/14", ticket),
      getJson("/v1/tickets/14/messages", collection([])),
      getJson("/v1/tickets/14/history", collection([])),
      getJson(
        "/v1/tickets/14/workflow-runs",
        collection([
          {
            run_id: "run-ticket-14",
            status: "completed",
            prompt: "Summarize the request",
            model: "gpt-test",
            response: "The customer needs account access.",
            purpose: "summarize",
            ticket_id: 14,
            input_tokens: 24,
            output_tokens: 11,
          },
        ]),
      ),
    );
    renderPage(<TicketPage />);

    expect(
      await screen.findByText("The customer needs account access."),
    ).toBeVisible();
    expect(screen.getByText("summarize")).toBeVisible();
    expect(screen.getByText("24 input · 11 output tokens")).toBeVisible();
  });

  it("shows the customer conversation and sends a public reply", async () => {
    mocks.router.pathname = "/tickets/[ticketId]";
    mocks.router.asPath = "/tickets/14";
    mocks.router.query = { ticketId: "14" };
    const bodies: unknown[] = [];
    server.use(
      ...signInWithTicketPermissions(),
      getJson("/v1/tickets/14", ticket),
      getJson(
        "/v1/tickets/14/messages",
        collection([
          {
            id: 1,
            author: { id: 1, name: "Ada Lovelace", username: "ada-lovelace" },
            body: "I cannot access my account.",
            is_internal: false,
            created_at: ticket.created_at,
          },
        ]),
      ),
      getJson("/v1/tickets/14/history", collection([])),
      http.post(apiUrl("/v1/tickets/14/messages"), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json(
          {
            id: 2,
            author: { id: 1, name: "Ada Lovelace", username: "ada-lovelace" },
            body: "Any update?",
            is_internal: false,
            created_at: ticket.updated_at,
          },
          { status: 201 },
        );
      }),
    );
    renderPage(<TicketPage />);

    expect(await screen.findByText("I cannot access my account.")).toBeVisible();
    await userEvent.type(screen.getByLabelText("Write a reply"), "Any update?");
    await userEvent.click(screen.getByRole("button", { name: "Send reply" }));

    await waitFor(() => {
      expect(bodies).toEqual([{ body: "Any update?" }]);
    });
  });

  it("lets support agents update ticket status and priority", async () => {
    mocks.router.pathname = "/tickets/[ticketId]";
    mocks.router.asPath = "/tickets/14";
    mocks.router.query = { ticketId: "14" };
    const bodies: unknown[] = [];
    server.use(
      ...signIn({
        roles: [makeRole({ slug: "agent" })],
        permissions: ["tickets:read", "tickets:update"].map((name) =>
          makePermission({ name }),
        ),
      }),
      getJson("/v1/tickets/14", ticket),
      getJson("/v1/tickets/14/messages", collection([])),
      getJson("/v1/tickets/14/history", collection([])),
      http.patch(apiUrl("/v1/tickets/14"), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json({ ...ticket, status: "pending" });
      }),
    );
    renderPage(<TicketPage />);

    await screen.findByRole("heading", { name: "Cannot sign in" });
    await userEvent.click(screen.getByRole("combobox", { name: "Status" }));
    await userEvent.click(await screen.findByRole("option", { name: "Pending" }));
    await userEvent.click(screen.getByRole("combobox", { name: "Priority" }));
    await userEvent.click(await screen.findByRole("option", { name: "High" }));
    await userEvent.click(
      screen.getByRole("button", { name: "Save changes" }),
    );

    await waitFor(() => {
      expect(bodies).toEqual([{ status: "pending", priority: "high" }]);
    });
    expect(await screen.findByText("Ticket updated")).toBeVisible();
  });

  it("shows errors when a ticket reply or update fails", async () => {
    mocks.router.pathname = "/tickets/[ticketId]";
    mocks.router.asPath = "/tickets/14";
    mocks.router.query = { ticketId: "14" };
    server.use(
      ...signIn({
        roles: [makeRole({ slug: "agent" })],
        permissions: ["tickets:read", "tickets:create", "tickets:update"].map(
          (name) => makePermission({ name }),
        ),
      }),
      getJson("/v1/tickets/14", ticket),
      getJson("/v1/tickets/14/messages", collection([])),
      getJson("/v1/tickets/14/history", collection([])),
      http.patch(apiUrl("/v1/tickets/14"), () =>
        HttpResponse.json(errorBody("ticket_error", "Ticket update failed"), {
          status: 500,
        }),
      ),
      http.post(apiUrl("/v1/tickets/14/messages"), () =>
        HttpResponse.json(errorBody("ticket_error", "Reply could not be sent"), {
          status: 500,
        }),
      ),
    );
    renderPage(<TicketPage />);

    await screen.findByRole("heading", { name: "Cannot sign in" });
    await userEvent.click(screen.getByRole("combobox", { name: "Status" }));
    await userEvent.click(await screen.findByRole("option", { name: "Pending" }));
    await userEvent.click(
      screen.getByRole("button", { name: "Save changes" }),
    );
    expect(await screen.findByText("Ticket update failed")).toBeVisible();

    await userEvent.type(screen.getByLabelText("Write a reply"), "Please help.");
    await userEvent.click(screen.getByRole("button", { name: "Send reply" }));
    expect(await screen.findByText("Reply could not be sent")).toBeVisible();
  });
});
