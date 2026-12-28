import { fireEvent, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeAll, beforeEach, describe, expect, it, vi } from "vitest";
import WorkflowsPage from "@/pages/workflows";
import { apiUrl, errorBody, getJson } from "../../support/api";
import { collection, makePermission, makeRun } from "../../support/fixtures";
import { server } from "../../support/server";
import { signIn as signInSession } from "../../support/session";
import { gate, readBody, renderPage } from "./helpers/render-page";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/workflows",
    asPath: "/workflows",
    isReady: true,
    query: {},
    push: vi.fn(() => Promise.resolve(true)),
    replace: vi.fn(() => Promise.resolve(true)),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

const models = {
  default: "gpt-test",
  data: [
    { id: "gpt-test", name: "GPT Test", provider: "test" },
    { id: "gpt-large", name: "GPT Large", provider: "test" },
  ],
};

const UUID_PATTERN =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

function signIn(options: Parameters<typeof signInSession>[0] = {}) {
  const workflowPermissions = ["workflows:create", "workflows:read"].map(
    (name) => makePermission({ name }),
  );
  return signInSession({
    ...options,
    permissions: [...workflowPermissions, ...(options.permissions ?? [])],
  });
}

beforeAll(() => {
  Element.prototype.hasPointerCapture = () => false;
  Element.prototype.setPointerCapture = () => undefined;
  Element.prototype.releasePointerCapture = () => undefined;
  Element.prototype.scrollIntoView = () => undefined;
});

async function writePrompt(prompt: string) {
  await userEvent.type(await screen.findByLabelText("Prompt"), prompt);
}

async function submitRun() {
  await userEvent.click(screen.getByRole("button", { name: "Run workflow" }));
}

describe("workflows page", () => {
  beforeEach(() => {
    mocks.router.asPath = "/workflows";
    mocks.router.replace.mockClear();
  });

  it("sends visitors to sign in", async () => {
    renderPage(<WorkflowsPage />);

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith({
        pathname: "/login",
        query: { next: "/workflows" },
      });
    });
  });

  it("blocks the workflow page without run read or create permission", async () => {
    const requested = vi.fn();
    server.use(
      ...signInSession(),
      http.get(apiUrl("/v1/models"), () => {
        requested();
        return HttpResponse.json(models);
      }),
      http.get(apiUrl("/v1/workflows/runs"), () => {
        requested();
        return HttpResponse.json(collection([]));
      }),
    );
    renderPage(<WorkflowsPage />);

    expect(
      await screen.findByText("You do not have access to this page"),
    ).toBeInTheDocument();
    expect(requested).not.toHaveBeenCalled();
    expect(screen.queryByRole("button", { name: "Run workflow" })).toBeNull();
  });

  it("does not show the run form to users with read-only workflow access", async () => {
    server.use(
      ...signInSession({
        permissions: [makePermission({ name: "workflows:read" })],
      }),
      getJson("/v1/workflows/runs", collection([])),
    );
    renderPage(<WorkflowsPage />);

    expect(
      await screen.findByText("Runs you start will appear here."),
    ).toBeVisible();
    expect(screen.queryByRole("button", { name: "Run workflow" })).toBeNull();
  });

  it("shows the run form, history, and an empty run panel", async () => {
    server.use(
      ...signIn(),
      getJson("/v1/models", models),
      getJson("/v1/workflows/runs", collection([])),
    );
    const page = renderPage(<WorkflowsPage />);

    expect(
      await screen.findByRole("heading", { name: "AI workflows" }),
    ).toBeVisible();
    expect(
      await screen.findByText("Start a run to see its progress here."),
    ).toBeInTheDocument();
    expect(
      await screen.findByText("Runs you start will appear here."),
    ).toBeInTheDocument();
    expect(
      await screen.findByRole("button", { name: "Run workflow" }),
    ).toBeDisabled();
    await waitFor(() => {
      expect(page.title()).toBe("AI workflows · Ignite");
    });
  });

  it("queues a run with the default model and a unique idempotency key", async () => {
    const bodies: unknown[] = [];
    const keys: (string | null)[] = [];
    server.use(
      ...signIn(),
      getJson("/v1/models", models),
      getJson("/v1/workflows/runs", collection([])),
      http.post(apiUrl("/v1/workflows/runs"), async ({ request }) => {
        bodies.push(await readBody(request));
        keys.push(request.headers.get("Idempotency-Key"));
        return HttpResponse.json(
          makeRun({
            status: "completed",
            prompt: "Summarize Ignite",
            response: "Ignite is a forum.",
          }),
          { status: 202 },
        );
      }),
    );
    renderPage(<WorkflowsPage />);
    await screen.findByRole("heading", { name: "AI workflows" });

    await writePrompt("  Summarize Ignite  ");
    await submitRun();

    expect(await screen.findByText("Ignite is a forum.")).toBeVisible();
    expect(bodies).toEqual([{ prompt: "Summarize Ignite", model: null }]);
    expect(keys).toHaveLength(1);
    expect(keys[0]).toMatch(UUID_PATTERN);
    expect(await screen.findByText("Workflow queued")).toBeInTheDocument();
    expect(screen.getByText("Completed")).toBeInTheDocument();
  });

  it("submits purpose, structured context, and prompt version metadata", async () => {
    const bodies: unknown[] = [];
    server.use(
      ...signIn(),
      getJson("/v1/models", models),
      getJson("/v1/workflows/runs", collection([])),
      http.post(apiUrl("/v1/workflows/runs"), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json(
          makeRun({
            status: "completed",
            purpose: "draft_reply",
            response: "Here is a draft.",
          }),
          { status: 202 },
        );
      }),
    );
    renderPage(<WorkflowsPage />);
    await screen.findByRole("heading", { name: "AI workflows" });

    await userEvent.click(
      await screen.findByRole("combobox", { name: "Workflow purpose" }),
    );
    await userEvent.click(
      await screen.findByRole("option", { name: "Draft reply" }),
    );
    await userEvent.click(await screen.findByText("Advanced options"));
    await userEvent.clear(screen.getByLabelText("Prompt version"));
    await userEvent.type(screen.getByLabelText("Prompt version"), "reply-v2");
    fireEvent.change(screen.getByLabelText("Structured context (JSON)"), {
      target: { value: '{"ticket_state":"open"}' },
    });
    await writePrompt("Draft a response");
    await submitRun();

    expect(await screen.findByText("Here is a draft.")).toBeVisible();
    expect(bodies).toEqual([
      {
        prompt: "Draft a response",
        model: null,
        purpose: "draft_reply",
        input_data: { ticket_state: "open" },
        prompt_version: "reply-v2",
      },
    ]);
  });

  it("links a run to a ticket the user can access", async () => {
    const bodies: unknown[] = [];
    server.use(
      ...signIn({
        permissions: [makePermission({ name: "tickets:read" })],
      }),
      getJson("/v1/models", models),
      getJson("/v1/workflows/runs", collection([])),
      getJson(
        "/v1/tickets?limit=100",
        collection([
          {
            id: 14,
            number: 14,
            title: "Cannot sign in",
          },
        ]),
      ),
      http.post(apiUrl("/v1/workflows/runs"), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json(
          makeRun({ status: "queued", ticket_id: 14 }),
          { status: 202 },
        );
      }),
    );
    renderPage(<WorkflowsPage />);
    await screen.findByRole("heading", { name: "AI workflows" });

    await userEvent.click(await screen.findByText("Advanced options"));
    await userEvent.click(
      await screen.findByRole("combobox", { name: "Link to a visible ticket" }),
    );
    await userEvent.click(
      await screen.findByRole("option", { name: "#14 · Cannot sign in" }),
    );
    await writePrompt("Summarize this ticket");
    await submitRun();

    expect(bodies).toEqual([
      { prompt: "Summarize this ticket", model: null, ticket_id: 14 },
    ]);
  });

  it("sends the model the user picked", async () => {
    const bodies: unknown[] = [];
    server.use(
      ...signIn(),
      getJson("/v1/models", models),
      getJson("/v1/workflows/runs", collection([])),
      http.post(apiUrl("/v1/workflows/runs"), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json(
          makeRun({ status: "completed", response: "Done." }),
          { status: 202 },
        );
      }),
    );
    renderPage(<WorkflowsPage />);
    await screen.findByRole("heading", { name: "AI workflows" });

    const modelSelect = await screen.findByRole("combobox", { name: "Model" });
    await userEvent.click(modelSelect);
    const modelOptions = await screen.findByRole("listbox");
    await userEvent.click(
      within(modelOptions).getByRole("option", { name: "GPT Large" }),
    );
    await writePrompt("Use the large model");
    await submitRun();

    expect(await screen.findByText("Done.")).toBeVisible();
    expect(bodies).toEqual([
      { prompt: "Use the large model", model: "gpt-large" },
    ]);
  });

  it("labels the default model with the catalog default", async () => {
    server.use(
      ...signIn(),
      getJson("/v1/models", models),
      getJson("/v1/workflows/runs", collection([])),
    );
    renderPage(<WorkflowsPage />);

    await waitFor(() => {
      expect(screen.getByRole("combobox", { name: "Model" })).toHaveTextContent(
        "Default (gpt-test)",
      );
    });
  });

  it("follows a queued run until it completes", async () => {
    let polls = 0;
    server.use(
      ...signIn(),
      getJson("/v1/models", models),
      getJson("/v1/workflows/runs", collection([])),
      http.post(apiUrl("/v1/workflows/runs"), () =>
        HttpResponse.json(
          makeRun({ status: "queued", prompt: "Long task", response: null }),
          { status: 202 },
        ),
      ),
      http.get(
        apiUrl("/v1/workflows/runs/11111111-1111-1111-1111-111111111111"),
        () => {
          polls += 1;
          if (polls === 1) {
            return HttpResponse.json(
              makeRun({ status: "running", response: null }),
            );
          }
          return HttpResponse.json(
            makeRun({ status: "completed", response: "All finished." }),
          );
        },
      ),
    );
    renderPage(<WorkflowsPage />);
    await screen.findByRole("heading", { name: "AI workflows" });

    await writePrompt("Long task");
    await submitRun();

    expect(
      await screen.findByText("The workflow is processing your prompt."),
    ).toBeInTheDocument();
    expect(
      await screen.findByText("All finished.", undefined, { timeout: 4000 }),
    ).toBeVisible();
    expect(polls).toBe(2);
    expect(
      screen.queryByText("The workflow is processing your prompt."),
    ).not.toBeInTheDocument();
  });

  it("shows a failed run's error", async () => {
    server.use(
      ...signIn(),
      getJson("/v1/models", models),
      getJson("/v1/workflows/runs", collection([])),
      http.post(apiUrl("/v1/workflows/runs"), () =>
        HttpResponse.json(
          makeRun({
            status: "failed",
            prompt: "Break things",
            response: null,
            error: "The model refused the request.",
          }),
          { status: 202 },
        ),
      ),
    );
    renderPage(<WorkflowsPage />);
    await screen.findByRole("heading", { name: "AI workflows" });

    await writePrompt("Break things");
    await submitRun();

    expect(
      await screen.findByText("The model refused the request."),
    ).toBeVisible();
    expect(screen.getAllByText("Failed").length).toBeGreaterThan(0);
  });

  it("disables the run button while the run is being queued", async () => {
    const hold = gate();
    server.use(
      ...signIn(),
      getJson("/v1/models", models),
      getJson("/v1/workflows/runs", collection([])),
      http.post(apiUrl("/v1/workflows/runs"), async () => {
        await hold.promise;
        return HttpResponse.json(
          makeRun({ status: "completed", response: "Queued and done." }),
          { status: 202 },
        );
      }),
    );
    renderPage(<WorkflowsPage />);
    await screen.findByRole("heading", { name: "AI workflows" });

    await writePrompt("Wait for me");
    await submitRun();

    expect(
      await screen.findByRole("button", { name: "Run workflow" }),
    ).toBeDisabled();
    hold.release();
    expect(await screen.findByText("Queued and done.")).toBeVisible();
  });

  it("re-checks a run after polling fails", async () => {
    let polls = 0;
    server.use(
      ...signIn(),
      getJson("/v1/models", models),
      getJson("/v1/workflows/runs", collection([])),
      http.post(apiUrl("/v1/workflows/runs"), () =>
        HttpResponse.json(makeRun({ status: "running", response: null }), {
          status: 202,
        }),
      ),
      http.get(
        apiUrl("/v1/workflows/runs/11111111-1111-1111-1111-111111111111"),
        () => {
          polls += 1;
          if (polls === 1) {
            return HttpResponse.json(
              errorBody("server_error", "Status unavailable."),
              { status: 500 },
            );
          }
          return HttpResponse.json(
            makeRun({ status: "completed", response: "Recovered." }),
          );
        },
      ),
    );
    renderPage(<WorkflowsPage />);
    await screen.findByRole("heading", { name: "AI workflows" });

    await writePrompt("Flaky");
    await submitRun();
    await userEvent.click(
      await screen.findByRole("button", { name: "Check again" }),
    );

    expect(await screen.findByText("Recovered.")).toBeVisible();
    expect(polls).toBe(2);
  });

  it("ignores a poll answer for a run the user has moved away from", async () => {
    const hold = gate();
    const other = makeRun({
      run_id: "66666666-6666-6666-6666-666666666666",
      status: "completed",
      prompt: "Other question",
      response: "Other answer.",
    });
    server.use(
      ...signIn(),
      getJson("/v1/models", models),
      getJson("/v1/workflows/runs", collection([other])),
      http.post(apiUrl("/v1/workflows/runs"), () =>
        HttpResponse.json(
          makeRun({
            status: "running",
            prompt: "Slow question",
            response: null,
          }),
          { status: 202 },
        ),
      ),
      http.get(
        apiUrl("/v1/workflows/runs/11111111-1111-1111-1111-111111111111"),
        async () => {
          await hold.promise;
          return HttpResponse.json(
            makeRun({ status: "completed", response: "Stale answer." }),
          );
        },
      ),
      getJson("/v1/workflows/runs/66666666-6666-6666-6666-666666666666", other),
    );
    renderPage(<WorkflowsPage />);
    await screen.findByRole("heading", { name: "AI workflows" });

    await writePrompt("Slow question");
    await submitRun();
    await screen.findByText("The workflow is processing your prompt.");
    await userEvent.click(
      screen.getByRole("button", { name: /Other question/ }),
    );
    expect(await screen.findByText("Other answer.")).toBeVisible();

    hold.release();
    await waitFor(() => {
      expect(
        screen.queryByText("The workflow is processing your prompt."),
      ).not.toBeInTheDocument();
    });
    expect(screen.queryByText("Stale answer.")).not.toBeInTheDocument();
    expect(screen.getByText("Other answer.")).toBeVisible();
  });

  it("ignores a poll failure for a run the user has moved away from", async () => {
    const hold = gate();
    const other = makeRun({
      run_id: "77777777-7777-7777-7777-777777777777",
      status: "completed",
      prompt: "Another question",
      response: "Another answer.",
    });
    server.use(
      ...signIn(),
      getJson("/v1/models", models),
      getJson("/v1/workflows/runs", collection([other])),
      http.post(apiUrl("/v1/workflows/runs"), () =>
        HttpResponse.json(
          makeRun({
            status: "running",
            prompt: "Doomed question",
            response: null,
          }),
          { status: 202 },
        ),
      ),
      http.get(
        apiUrl("/v1/workflows/runs/11111111-1111-1111-1111-111111111111"),
        async () => {
          await hold.promise;
          return HttpResponse.json(errorBody("server_error", "Gone."), {
            status: 500,
          });
        },
      ),
      getJson("/v1/workflows/runs/77777777-7777-7777-7777-777777777777", other),
    );
    renderPage(<WorkflowsPage />);
    await screen.findByRole("heading", { name: "AI workflows" });

    await writePrompt("Doomed question");
    await submitRun();
    await screen.findByText("The workflow is processing your prompt.");
    await userEvent.click(
      screen.getByRole("button", { name: /Another question/ }),
    );
    expect(await screen.findByText("Another answer.")).toBeVisible();

    hold.release();
    await waitFor(() => {
      expect(
        screen.queryByText("The workflow is processing your prompt."),
      ).not.toBeInTheDocument();
    });
    expect(
      screen.queryByRole("button", { name: "Check again" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByText("Gone.")).not.toBeInTheDocument();
  });

  it("shows the API message when a run cannot be queued", async () => {
    server.use(
      ...signIn(),
      getJson("/v1/models", models),
      getJson("/v1/workflows/runs", collection([])),
      http.post(apiUrl("/v1/workflows/runs"), () =>
        HttpResponse.json(
          errorBody("rate_limited", "Too many runs. Wait a minute."),
          { status: 429 },
        ),
      ),
    );
    renderPage(<WorkflowsPage />);
    await screen.findByRole("heading", { name: "AI workflows" });

    await writePrompt("Spam");
    await submitRun();

    expect(
      await screen.findByText("Too many runs. Wait a minute."),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Start a run to see its progress here."),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Run workflow" })).toBeEnabled();
  });

  it("lists earlier runs and shows the one that is picked", async () => {
    const earlier = makeRun({
      run_id: "22222222-2222-2222-2222-222222222222",
      status: "completed",
      prompt: "Earlier question",
      response: "Earlier answer.",
    });
    const unknownStatus = makeRun({
      run_id: "33333333-3333-3333-3333-333333333333",
      status: null,
      prompt: "Pending question",
      response: null,
    });
    server.use(
      ...signIn(),
      getJson("/v1/models", models),
      getJson("/v1/workflows/runs", collection([earlier, unknownStatus])),
    );
    renderPage(<WorkflowsPage />);

    const history = await screen.findByRole("button", {
      name: /Earlier question/,
    });
    expect(within(history).getByText("Completed")).toBeInTheDocument();
    const pending = screen.getByRole("button", { name: /Pending question/ });
    expect(within(pending).getByText("Queued")).toBeInTheDocument();

    await userEvent.click(history);

    expect(await screen.findByText("Earlier answer.")).toBeVisible();
    expect(history).toHaveAttribute("aria-pressed", "true");
  });

  it("follows a run picked from history until it finishes", async () => {
    const running = makeRun({
      run_id: "44444444-4444-4444-4444-444444444444",
      status: "running",
      prompt: "Still going",
      response: null,
    });
    let polls = 0;
    server.use(
      ...signIn(),
      getJson("/v1/models", models),
      getJson("/v1/workflows/runs", collection([running])),
      http.get(
        apiUrl("/v1/workflows/runs/44444444-4444-4444-4444-444444444444"),
        () => {
          polls += 1;
          return HttpResponse.json(
            makeRun({
              ...running,
              status: "failed",
              error: "Timed out.",
            }),
          );
        },
      ),
    );
    renderPage(<WorkflowsPage />);

    await userEvent.click(
      await screen.findByRole("button", { name: /Still going/ }),
    );

    expect(await screen.findByText("Timed out.")).toBeVisible();
    expect(polls).toBe(1);
  });

  it("cancels a queued run from its status panel", async () => {
    const queued = makeRun({
      run_id: "66666666-6666-6666-6666-666666666666",
      status: "queued",
      prompt: "Queued run",
      response: null,
    });
    const cancellations: string[] = [];
    server.use(
      ...signIn(),
      getJson("/v1/models", models),
      getJson("/v1/workflows/runs", collection([queued])),
      getJson(`/v1/workflows/runs/${queued.run_id}`, queued),
      http.post(
        apiUrl(`/v1/workflows/runs/${queued.run_id}/cancel`),
        ({ request }) => {
          cancellations.push(request.method);
          return HttpResponse.json({ ...queued, status: "cancelled" });
        },
      ),
    );
    renderPage(<WorkflowsPage />);

    await userEvent.click(
      await screen.findByRole("button", { name: /Queued run/ }),
    );
    await userEvent.click(
      await screen.findByRole("button", { name: "Cancel run" }),
    );

    expect(await screen.findByText("Cancelled")).toBeVisible();
    expect(cancellations).toEqual(["POST"]);
  });

  it("refreshes history after a run is queued", async () => {
    let history = [] as ReturnType<typeof makeRun>[];
    server.use(
      ...signIn(),
      getJson("/v1/models", models),
      http.get(apiUrl("/v1/workflows/runs"), () =>
        HttpResponse.json(collection(history)),
      ),
      http.post(apiUrl("/v1/workflows/runs"), () => {
        history = [
          makeRun({
            run_id: "55555555-5555-5555-5555-555555555555",
            status: "completed",
            prompt: "Fresh question",
            response: "Fresh answer.",
          }),
        ];
        return HttpResponse.json(history[0], { status: 202 });
      }),
    );
    renderPage(<WorkflowsPage />);
    await screen.findByText("Runs you start will appear here.");

    await writePrompt("Fresh question");
    await submitRun();

    expect(
      await screen.findByRole("button", { name: /Fresh question/ }),
    ).toBeVisible();
  });

  it("offers a retry when the model catalog fails to load", async () => {
    let attempts = 0;
    server.use(
      ...signIn(),
      getJson("/v1/workflows/runs", collection([])),
      http.get(apiUrl("/v1/models"), () => {
        attempts += 1;
        if (attempts === 1) {
          return HttpResponse.json(
            errorBody("server_error", "The model catalog is offline."),
            { status: 500 },
          );
        }
        return HttpResponse.json(models);
      }),
    );
    renderPage(<WorkflowsPage />);

    expect(
      await screen.findByText("The model catalog is offline."),
    ).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));

    await waitFor(() => {
      expect(screen.getByRole("combobox", { name: "Model" })).toHaveTextContent(
        "Default (gpt-test)",
      );
    });
    expect(attempts).toBe(2);
  });
});
