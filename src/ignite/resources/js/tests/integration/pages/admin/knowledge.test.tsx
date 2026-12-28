import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import AdminKnowledgePage from "@/pages/admin/knowledge";
import type {
  KnowledgeBase,
  KnowledgeDocument,
  KnowledgeSource,
} from "@/lib/api";
import { apiUrl, errorBody } from "../../../support/api";
import {
  collection,
  makePermission,
  makeUser,
} from "../../../support/fixtures";
import { server } from "../../../support/server";
import { signIn, signInAsAdmin } from "../../../support/session";
import { readBody, renderPage } from "../helpers/render-page";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/admin/knowledge",
    asPath: "/admin/knowledge",
    isReady: true,
    query: {},
    push: vi.fn(() => Promise.resolve(true)),
    replace: vi.fn(() => Promise.resolve(true)),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

const base: KnowledgeBase = {
  id: 1,
  name: "Support knowledge",
  description: "Approved support content.",
};

const manualSource: KnowledgeSource = {
  id: 9,
  knowledge_base_id: 1,
  name: "Refund policy",
  source_type: "manual",
  status: "ready",
  content_type: "text/markdown",
  origin_uri: null,
  version: 2,
  checksum: "a".repeat(64),
  enabled: true,
  last_synced_at: null,
  ingestion_error: null,
  document_count: 1,
  created_at: "2026-01-02T03:04:05.000Z",
  updated_at: "2026-01-02T03:04:05.000Z",
};

const urlSource: KnowledgeSource = {
  ...manualSource,
  id: 10,
  name: "Help center",
  source_type: "url",
  status: "failed",
  content_type: null,
  origin_uri: "https://docs.example.test/help",
  enabled: false,
  ingestion_error: "The source is unavailable.",
  document_count: 2,
};

const document: KnowledgeDocument = {
  id: 99,
  source_id: manualSource.id,
  title: "Refund policy",
  content: "Refunds within 30 days.",
  content_type: "text/markdown",
  origin_uri: null,
  version: 2,
  checksum: "b".repeat(64),
  metadata: { source_type: "manual" },
  processed_at: null,
  created_at: "2026-01-02T03:04:05.000Z",
  updated_at: "2026-01-02T03:04:05.000Z",
};

function signInWithPermissions(permissions: string[]) {
  return signIn({
    user: makeUser({ id: 7, username: "reviewer" }),
    permissions: permissions.map((name) => makePermission({ name })),
  });
}

function sourceCard(name: string): HTMLElement {
  const card = screen
    .getByText(name)
    .closest<HTMLElement>('[data-slot="card"]');
  if (!card) throw new Error(`No source card for ${name}`);
  return card;
}

function knowledgeHandlers(
  sources: KnowledgeSource[],
  options: { documents?: KnowledgeDocument[] } = {},
) {
  let currentBase = base;
  let currentSources = sources;
  const calls = { base: 0, sources: 0, deleted: 0, enabled: [] as boolean[] };
  const handlers = [
    http.get(apiUrl("/v1/knowledge/base"), () => {
      calls.base += 1;
      return HttpResponse.json(currentBase);
    }),
    http.put(apiUrl("/v1/knowledge/base"), async ({ request }) => {
      const body = (await readBody(request)) as Pick<
        KnowledgeBase,
        "name" | "description"
      >;
      currentBase = { ...currentBase, ...body };
      return HttpResponse.json(currentBase);
    }),
    http.get(apiUrl("/v1/knowledge/sources"), () => {
      calls.sources += 1;
      return HttpResponse.json(collection(currentSources));
    }),
    http.get(
      apiUrl("/v1/knowledge/sources/9/documents"),
      () => HttpResponse.json(collection(options.documents ?? [document])),
    ),
    http.put(
      apiUrl("/v1/knowledge/sources/9/enabled"),
      async ({ request }) => {
        const body = (await readBody(request)) as { enabled: boolean };
        calls.enabled.push(body.enabled);
        currentSources = currentSources.map((source) =>
          source.id === 9
            ? {
                ...source,
                enabled: body.enabled,
                status: body.enabled ? "ready" : "disabled",
              }
            : source,
        );
        return HttpResponse.json(currentSources.find(({ id }) => id === 9));
      },
    ),
    http.post(apiUrl("/v1/knowledge/sources/9/refresh"), () => {
      currentSources = currentSources.map((source) =>
        source.id === 9 ? { ...source, status: "pending" } : source,
      );
      return HttpResponse.json(currentSources.find(({ id }) => id === 9), {
        status: 202,
      });
    }),
    http.delete(apiUrl("/v1/knowledge/sources/10"), () => {
      calls.deleted += 1;
      currentSources = currentSources.filter(({ id }) => id !== 10);
      return new HttpResponse(null, { status: 204 });
    }),
  ];
  return { handlers, calls };
}

describe("admin knowledge page", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    mocks.router.asPath = "/admin/knowledge";
    mocks.router.replace.mockClear();
  });

  it("sends visitors to sign in", async () => {
    renderPage(<AdminKnowledgePage />);
    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith({
        pathname: "/login",
        query: { next: "/admin/knowledge" },
      });
    });
  });

  it("explains the access requirement without loading private data", async () => {
    const requested = vi.fn();
    server.use(
      ...signInWithPermissions([]),
      http.get(apiUrl("/v1/knowledge/base"), () => {
        requested();
        return HttpResponse.json(base);
      }),
      http.get(apiUrl("/v1/knowledge/sources"), () => {
        requested();
        return HttpResponse.json(collection([]));
      }),
    );
    renderPage(<AdminKnowledgePage />);

    expect(
      await screen.findByText("You do not have access to this page"),
    ).toBeVisible();
    expect(requested).not.toHaveBeenCalled();
  });

  it("shows sources to readers without exposing management actions", async () => {
    const { handlers } = knowledgeHandlers([manualSource]);
    server.use(
      ...signInWithPermissions([
        "knowledge_bases:read",
        "knowledge_sources:read",
      ]),
      ...handlers,
    );
    renderPage(<AdminKnowledgePage />);

    expect(await screen.findByText("Refund policy")).toBeVisible();
    expect(screen.getByDisplayValue(base.name)).toBeDisabled();
    expect(
      screen.queryByRole("button", { name: "Add source" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Request re-ingestion" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Delete source" })).toBeNull();
  });

  it("omits the knowledge-base summary when the base is unavailable", async () => {
    server.use(
      ...signInWithPermissions([
        "knowledge_bases:read",
        "knowledge_sources:read",
      ]),
      http.get(apiUrl("/v1/knowledge/base"), () => HttpResponse.json(null)),
      http.get(apiUrl("/v1/knowledge/sources"), () =>
        HttpResponse.json(collection([])),
      ),
    );
    renderPage(<AdminKnowledgePage />);

    expect(await screen.findByText("Sources")).toBeVisible();
    expect(screen.queryByText("Registered sources")).not.toBeInTheDocument();
    expect(
      screen.queryByRole("heading", { name: "Application knowledge" }),
    ).not.toBeInTheDocument();
  });

  it("manages metadata, source lifecycle, and version history", async () => {
    const { handlers, calls } = knowledgeHandlers(
      [manualSource, urlSource],
      { documents: [document] },
    );
    server.use(...signInAsAdmin(), ...handlers);
    renderPage(<AdminKnowledgePage />);

    expect(await screen.findByText("Refund policy")).toBeVisible();
    expect(screen.getByText("The source is unavailable.")).toBeVisible();
    expect(screen.getByText("text/markdown · version 2 · 1 document version"))
      .toBeVisible();
    expect(
      screen.getByText(
        "https://docs.example.test/help · 2 document versions",
      ),
    ).toBeVisible();

    await userEvent.clear(screen.getByLabelText("Name"));
    await userEvent.type(screen.getByLabelText("Name"), "Support library");
    await userEvent.clear(screen.getByLabelText("Description"));
    await userEvent.type(
      screen.getByLabelText("Description"),
      "Updated material.",
    );
    await userEvent.click(screen.getByRole("button", { name: "Save changes" }));
    expect(await screen.findByText("Knowledge base updated")).toBeVisible();

    await userEvent.click(
      within(sourceCard("Refund policy")).getByRole("button", {
        name: "View versions",
      }),
    );
    expect(await screen.findByText("Version 2 · bbbbbbbbbbbb")).toBeVisible();
    expect(screen.getByText("Refunds within 30 days.")).toBeVisible();
    await userEvent.click(
      within(sourceCard("Refund policy")).getByRole("button", {
        name: "Hide versions",
      }),
    );

    await userEvent.click(
      within(sourceCard("Refund policy")).getByRole("button", {
        name: "Request re-ingestion",
      }),
    );
    expect(await screen.findByText("pending", { exact: true })).toBeVisible();
    expect(
      within(sourceCard("Help center")).getByRole("button", {
        name: "Enable",
      }),
    ).toBeVisible();
    await userEvent.click(
      within(sourceCard("Refund policy")).getByRole("button", {
        name: "Disable",
      }),
    );
    await waitFor(() => {
      expect(calls.enabled).toEqual([false]);
    });
    expect(await screen.findByText("disabled", { exact: true })).toBeVisible();
    expect(await screen.findByText("Help center")).toBeVisible();

    await userEvent.click(
      within(sourceCard("Help center")).getByRole("button", {
        name: "Delete source",
      }),
    );
    const confirmation = await screen.findByRole("alertdialog");
    expect(confirmation).toHaveTextContent(
      "This permanently removes the source and its 2 saved document versions.",
    );
    await userEvent.click(
      within(confirmation).getByRole("button", { name: "Delete source" }),
    );
    expect(await screen.findByText("Knowledge source deleted")).toBeVisible();
    expect(screen.queryByText("Help center")).not.toBeInTheDocument();
    expect(calls.deleted).toBe(1);
  });

  it("can retry a failed load", async () => {
    let attempts = 0;
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/knowledge/base"), () => {
        attempts += 1;
        if (attempts === 1) {
          return HttpResponse.json(
            errorBody("server_error", "Knowledge base unavailable."),
            { status: 500 },
          );
        }
        return HttpResponse.json(base);
      }),
      http.get(apiUrl("/v1/knowledge/sources"), () =>
        HttpResponse.json(collection([])),
      ),
    );
    renderPage(<AdminKnowledgePage />);

    expect(await screen.findByText("Knowledge base unavailable.")).toBeVisible();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByText("Application knowledge")).toBeVisible();
    expect(attempts).toBe(2);
  });

  it("reports source operation errors and history loading errors", async () => {
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/knowledge/base"), () =>
        HttpResponse.json(base),
      ),
      http.get(apiUrl("/v1/knowledge/sources"), () =>
        HttpResponse.json(collection([manualSource])),
      ),
      http.get(apiUrl("/v1/knowledge/sources/9/documents"), () =>
        HttpResponse.json(
          errorBody("server_error", "Versions are unavailable."),
          { status: 500 },
        ),
      ),
      http.post(apiUrl("/v1/knowledge/sources/9/refresh"), () =>
        HttpResponse.json(
          errorBody("server_error", "Refresh is unavailable."),
          { status: 500 },
        ),
      ),
    );
    renderPage(<AdminKnowledgePage />);
    await screen.findByText("Refund policy");

    await userEvent.click(
      screen.getByRole("button", { name: "Request re-ingestion" }),
    );
    expect(await screen.findByText("Refresh is unavailable.")).toBeVisible();
    await userEvent.click(
      screen.getByRole("button", { name: "View versions" }),
    );
    expect(await screen.findByText("Versions are unavailable.")).toBeVisible();
    await userEvent.click(screen.getByRole("button", { name: "Hide versions" }));
    await userEvent.click(screen.getByRole("button", { name: "View versions" }));
    expect(screen.getByText("Versions are unavailable.")).toBeVisible();
  });

  it("leaves a source undeleted when the confirmation is declined", async () => {
    const { handlers, calls } = knowledgeHandlers([urlSource]);
    server.use(...signInAsAdmin(), ...handlers);
    renderPage(<AdminKnowledgePage />);
    await screen.findByText("Help center");

    await userEvent.click(screen.getByRole("button", { name: "Delete source" }));
    const confirmation = await screen.findByRole("alertdialog");
    await userEvent.click(
      within(confirmation).getByRole("button", { name: "Cancel" }),
    );
    expect(screen.getByText("Help center")).toBeVisible();
    expect(calls.deleted).toBe(0);
  });
});
