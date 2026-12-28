import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ThreadPage from "@/pages/threads/[slug]";
import { apiUrl, errorBody, getJson, jsonHandler } from "../../../support/api";
import {
  collection,
  makePermission,
  makeReply,
  makeRole,
  makeThread,
  makeUser,
} from "../../../support/fixtures";
import { server } from "../../../support/server";
import { signIn } from "../../../support/session";
import { readBody, renderPage } from "../helpers/render-page";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/threads/[slug]",
    asPath: "/threads/first-thread",
    isReady: true,
    query: {},
    push: vi.fn(() => Promise.resolve(true)),
    replace: vi.fn(() => Promise.resolve(true)),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

// The signed-in user (id 1) is the author of the thread and of `ownReply`.
const me = makeUser();
const grace = makeUser({ id: 2, name: "Grace Hopper", username: "grace" });

const thread = makeThread({
  id: 10,
  slug: "first-thread",
  title: "First thread",
  body: "Hello forum.",
  channel_slug: "general",
  author: me,
});

const ownReply = makeReply({ id: 6, body: "My own reply.", author: me });
const graceReply = makeReply({ id: 5, body: "Looks good.", author: grace });

/**
 * Signs in as someone other than the thread author, with the given
 * permissions.
 */
function signInAsOther(permissions: string[] = []) {
  return signIn({
    user: makeUser({ id: 9, username: "other", name: "Olive Other" }),
    permissions: ["threads:read", "replies:read", ...permissions].map((name) =>
      makePermission({ name }),
    ),
  });
}

/**
 * Signs in as the thread author, who may also reply.
 */
function signInAsAuthor(permissions: string[] = ["replies:create"]) {
  return signIn({
    user: me,
    permissions: ["threads:read", "replies:read", ...permissions].map((name) =>
      makePermission({ name }),
    ),
  });
}

function threadHandlers(replies = [graceReply, ownReply]) {
  return [
    getJson("/v1/threads/first-thread", thread),
    getJson("/v1/threads/first-thread/replies", collection(replies)),
  ];
}

function replyItem(body: string): HTMLElement {
  const item = screen.getByText(body).closest("li");
  if (!item) {
    throw new Error(`No reply item for ${body}`);
  }
  return item;
}

function editorFor(originalBody: string): HTMLElement {
  const item = screen.getByDisplayValue(originalBody).closest("li");
  if (!item) {
    throw new Error(`No reply editor for ${originalBody}`);
  }
  return item;
}

describe("thread page", () => {
  beforeEach(() => {
    mocks.router.asPath = "/threads/first-thread";
    mocks.router.query = { slug: "first-thread" };
    mocks.router.replace.mockClear();
    mocks.router.push.mockClear();
  });

  it("sends visitors to sign in and returns them to the thread", async () => {
    renderPage(<ThreadPage />);

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith({
        pathname: "/login",
        query: { next: "/threads/first-thread" },
      });
    });
  });

  it("does not request a thread without threads:read", async () => {
    const requested = vi.fn();
    server.use(
      ...signIn({ user: me }),
      http.get(apiUrl("/v1/threads/first-thread"), () => {
        requested();
        return HttpResponse.json(thread);
      }),
      http.get(apiUrl("/v1/threads/first-thread/replies"), () => {
        requested();
        return HttpResponse.json(collection([ownReply]));
      }),
    );
    renderPage(<ThreadPage />);

    expect(
      await screen.findByText("You do not have access to this page"),
    ).toBeVisible();
    await screen.findByText("AL");
    expect(requested).not.toHaveBeenCalled();
  });

  it("allows creating replies without requesting reply history without replies:read", async () => {
    const listed = vi.fn();
    server.use(
      ...signIn({
        user: me,
        permissions: [
          makePermission({ name: "threads:read" }),
          makePermission({ name: "replies:create" }),
        ],
      }),
      getJson("/v1/threads/first-thread", thread),
      http.get(apiUrl("/v1/threads/first-thread/replies"), () => {
        listed();
        return HttpResponse.json(collection([ownReply]));
      }),
    );
    renderPage(<ThreadPage />);

    expect(
      await screen.findByRole("heading", { name: "First thread" }),
    ).toBeVisible();
    expect(
      await screen.findByLabelText("Write a reply"),
    ).toBeInTheDocument();
    expect(
      screen.getByText("You do not have permission to view replies."),
    ).toBeVisible();
    expect(screen.queryByText("My own reply.")).not.toBeInTheDocument();
    expect(listed).not.toHaveBeenCalled();
  });

  it("shows the thread with its author, body, and breadcrumbs", async () => {
    server.use(...signInAsAuthor(), ...threadHandlers());
    const page = renderPage(<ThreadPage />);

    expect(
      await screen.findByRole("heading", { name: "First thread" }),
    ).toBeVisible();
    expect(screen.getByText("Hello forum.")).toBeInTheDocument();
    expect(
      screen.getByText(/^Started .+ by Ada Lovelace$/),
    ).toBeInTheDocument();
    const crumbs = within(
      screen.getByRole("navigation", { name: "breadcrumb" }),
    );
    expect(crumbs.getByRole("link", { name: "Channels" })).toHaveAttribute(
      "href",
      "/dashboard",
    );
    expect(crumbs.getByRole("link", { name: "Channel" })).toHaveAttribute(
      "href",
      "/channels/general",
    );
    expect(crumbs.getByText("First thread")).toBeInTheDocument();
    await waitFor(() => {
      expect(page.title()).toBe("First thread · Ignite");
    });
  });

  it("hides edit and delete actions from the owner without matching permissions", async () => {
    server.use(...signInAsAuthor(), ...threadHandlers());
    renderPage(<ThreadPage />);
    await screen.findByRole("heading", { name: "First thread" });

    expect(
      screen.queryByRole("button", { name: "Edit" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
    expect(
      within(replyItem("My own reply.")).queryByRole("button", {
        name: "Edit",
      }),
    ).not.toBeInTheDocument();
    expect(
      within(replyItem("My own reply.")).queryByRole("button", {
        name: "Delete",
      }),
    ).not.toBeInTheDocument();
  });

  it("shows who the thread is assigned to", async () => {
    server.use(
      ...signInAsAuthor(),
      getJson(
        "/v1/threads/first-thread",
        makeThread({
          ...thread,
          assigned_to: { id: 3, name: "Linus Torvalds", username: "linus" },
        }),
      ),
      getJson("/v1/threads/first-thread/replies", collection([])),
    );
    renderPage(<ThreadPage />);

    expect(await screen.findByText("With Linus Torvalds")).toBeInTheDocument();
  });

  it("counts the replies and invites the first one when there are none", async () => {
    server.use(...signInAsAuthor(), ...threadHandlers([]));
    renderPage(<ThreadPage />);

    expect(
      await screen.findByRole("heading", { name: "Replies" }),
    ).toBeVisible();
    expect(
      screen.getByRole("textbox", { name: "Write a reply" }),
    ).toHaveAttribute("placeholder", "Reply to Ada Lovelace");
  });

  it("counts a single reply in the singular", async () => {
    server.use(
      ...signInAsAuthor(),
      getJson("/v1/threads/first-thread", thread),
      getJson("/v1/threads/first-thread/replies", collection([graceReply])),
    );
    renderPage(<ThreadPage />);

    expect(
      await screen.findByRole("heading", { name: "1 reply" }),
    ).toBeVisible();
  });

  it("counts several replies in the plural", async () => {
    server.use(...signInAsAuthor(), ...threadHandlers());
    renderPage(<ThreadPage />);

    expect(
      await screen.findByRole("heading", { name: "2 replies" }),
    ).toBeVisible();
  });

  it("posts a reply, clears the composer, and shows the new reply", async () => {
    const bodies: unknown[] = [];
    let replies = [graceReply];
    server.use(
      ...signInAsAuthor(),
      getJson("/v1/threads/first-thread", thread),
      http.get(apiUrl("/v1/threads/first-thread/replies"), () =>
        HttpResponse.json(collection(replies)),
      ),
      http.post(
        apiUrl("/v1/threads/first-thread/replies"),
        async ({ request }) => {
          bodies.push(await readBody(request));
          const created = makeReply({
            id: 7,
            body: "Thanks for sharing.",
            author: me,
          });
          replies = [...replies, created];
          return HttpResponse.json(created, { status: 201 });
        },
      ),
    );
    renderPage(<ThreadPage />);

    const composer = await screen.findByRole("textbox", {
      name: "Write a reply",
    });
    expect(screen.getByRole("button", { name: "Post reply" })).toBeDisabled();
    await userEvent.type(composer, "  Thanks for sharing.  ");
    await userEvent.click(screen.getByRole("button", { name: "Post reply" }));

    expect(await screen.findByText("Thanks for sharing.")).toBeInTheDocument();
    expect(bodies).toEqual([{ body: "Thanks for sharing." }]);
    expect(composer).toHaveValue("");
  });

  it("shows the API message when a reply cannot be posted", async () => {
    server.use(
      ...signInAsAuthor(),
      ...threadHandlers(),
      jsonHandler(
        "post",
        "/v1/threads/first-thread/replies",
        errorBody("validation_error", "Replies are closed."),
        422,
      ),
    );
    renderPage(<ThreadPage />);

    await userEvent.type(
      await screen.findByRole("textbox", { name: "Write a reply" }),
      "Too late",
    );
    await userEvent.click(screen.getByRole("button", { name: "Post reply" }));

    expect(await screen.findByText("Replies are closed.")).toBeInTheDocument();
    expect(screen.getByRole("textbox", { name: "Write a reply" })).toHaveValue(
      "Too late",
    );
  });

  it("edits the reply text the user wrote and saves it", async () => {
    const bodies: unknown[] = [];
    server.use(
      ...signInAsAuthor(["replies:create", "replies:update"]),
      ...threadHandlers(),
      http.put(apiUrl("/v1/replies/6"), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json(
          makeReply({ ...ownReply, body: "Edited reply." }),
        );
      }),
    );
    renderPage(<ThreadPage />);
    await screen.findByText("My own reply.");

    await userEvent.click(
      within(replyItem("My own reply.")).getByRole("button", { name: "Edit" }),
    );
    const editing = editorFor("My own reply.");
    expect(within(editing).getByRole("textbox")).toHaveValue("My own reply.");
    await userEvent.clear(within(editing).getByRole("textbox"));
    await userEvent.type(
      within(editing).getByRole("textbox"),
      "  Edited reply.  ",
    );
    await userEvent.click(
      within(editing).getByRole("button", { name: "Save" }),
    );

    expect(await screen.findByText("Reply updated")).toBeInTheDocument();
    expect(bodies).toEqual([{ body: "Edited reply." }]);
  });

  it("discards an edit when cancelled", async () => {
    const bodies: unknown[] = [];
    server.use(
      ...signInAsAuthor(["replies:create", "replies:update"]),
      ...threadHandlers(),
      http.put(apiUrl("/v1/replies/6"), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json(ownReply);
      }),
    );
    renderPage(<ThreadPage />);
    await screen.findByText("My own reply.");

    await userEvent.click(
      within(replyItem("My own reply.")).getByRole("button", { name: "Edit" }),
    );
    const editing = editorFor("My own reply.");
    await userEvent.type(within(editing).getByRole("textbox"), " changed");
    await userEvent.click(
      within(editing).getByRole("button", { name: "Cancel" }),
    );

    expect(await screen.findByText("My own reply.")).toBeVisible();
    expect(bodies).toEqual([]);
  });

  it("shows the API message when a reply edit is rejected", async () => {
    server.use(
      ...signInAsAuthor(["replies:create", "replies:update"]),
      ...threadHandlers(),
      jsonHandler(
        "put",
        "/v1/replies/6",
        errorBody("forbidden", "This reply is locked."),
        403,
      ),
    );
    renderPage(<ThreadPage />);
    await screen.findByText("My own reply.");

    await userEvent.click(
      within(replyItem("My own reply.")).getByRole("button", { name: "Edit" }),
    );
    await userEvent.click(
      within(editorFor("My own reply.")).getByRole("button", { name: "Save" }),
    );

    expect(
      await screen.findByText("This reply is locked."),
    ).toBeInTheDocument();
  });

  it("deletes the user's own reply after confirmation", async () => {
    const deletes = vi.fn();
    let replies = [graceReply, ownReply];
    server.use(
      ...signInAsAuthor(["replies:create", "replies:delete"]),
      getJson("/v1/threads/first-thread", thread),
      http.get(apiUrl("/v1/threads/first-thread/replies"), () =>
        HttpResponse.json(collection(replies)),
      ),
      http.delete(apiUrl("/v1/replies/6"), () => {
        deletes();
        replies = [graceReply];
        return new HttpResponse(null, { status: 204 });
      }),
    );
    renderPage(<ThreadPage />);
    await screen.findByText("My own reply.");

    await userEvent.click(
      within(replyItem("My own reply.")).getByRole("button", {
        name: "Delete",
      }),
    );
    const confirm = await screen.findByRole("alertdialog");
    await userEvent.click(
      within(confirm).getByRole("button", { name: "Delete" }),
    );

    expect(await screen.findByText("Reply deleted")).toBeInTheDocument();
    expect(deletes).toHaveBeenCalledTimes(1);
    await waitFor(() => {
      expect(screen.queryByText("My own reply.")).not.toBeInTheDocument();
    });
  });

  it("shows the API message when a reply cannot be deleted", async () => {
    server.use(
      ...signInAsAuthor(["replies:create", "replies:delete"]),
      ...threadHandlers(),
      jsonHandler(
        "delete",
        "/v1/replies/6",
        errorBody("forbidden", "Replies cannot be removed."),
        403,
      ),
    );
    renderPage(<ThreadPage />);
    await screen.findByText("My own reply.");

    await userEvent.click(
      within(replyItem("My own reply.")).getByRole("button", {
        name: "Delete",
      }),
    );
    const confirm = await screen.findByRole("alertdialog");
    await userEvent.click(
      within(confirm).getByRole("button", { name: "Delete" }),
    );

    expect(
      await screen.findByText("Replies cannot be removed."),
    ).toBeInTheDocument();
  });

  it("hides reply actions on other people's replies without moderation rights", async () => {
    server.use(...signInAsOther(), ...threadHandlers([graceReply]));
    renderPage(<ThreadPage />);
    await screen.findByText("Looks good.");

    expect(
      within(replyItem("Looks good.")).queryByRole("button", { name: "Edit" }),
    ).not.toBeInTheDocument();
    expect(
      within(replyItem("Looks good.")).queryByRole("button", {
        name: "Delete",
      }),
    ).not.toBeInTheDocument();
  });

  it("does not let non-admins manage other people's replies even with permissions", async () => {
    server.use(
      ...signInAsOther(["replies:update", "replies:delete"]),
      ...threadHandlers([graceReply]),
    );
    renderPage(<ThreadPage />);
    await screen.findByText("Looks good.");

    expect(
      within(replyItem("Looks good.")).queryByRole("button", { name: "Edit" }),
    ).not.toBeInTheDocument();
    expect(
      within(replyItem("Looks good.")).queryByRole("button", {
        name: "Delete",
      }),
    ).not.toBeInTheDocument();
  });

  it("lets administrators manage other people's replies", async () => {
    server.use(
      ...signIn({
        user: makeUser({ id: 9, username: "admin-other", name: "Admin" }),
        roles: [makeRole({ slug: "admin" })],
      }),
      ...threadHandlers([graceReply]),
    );
    renderPage(<ThreadPage />);
    await screen.findByText("Looks good.");

    expect(
      within(replyItem("Looks good.")).getByRole("button", { name: "Edit" }),
    ).toBeVisible();
    expect(
      within(replyItem("Looks good.")).getByRole("button", { name: "Delete" }),
    ).toBeVisible();
  });
  it("explains that replying is not allowed without replies:create", async () => {
    server.use(...signInAsOther(), ...threadHandlers([graceReply]));
    renderPage(<ThreadPage />);

    expect(
      await screen.findByText("You cannot reply in this thread."),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("textbox", { name: "Write a reply" }),
    ).not.toBeInTheDocument();
  });

  it("shows the API message when replies cannot be loaded and retries", async () => {
    let attempts = 0;
    server.use(
      ...signInAsAuthor(),
      getJson("/v1/threads/first-thread", thread),
      http.get(apiUrl("/v1/threads/first-thread/replies"), () => {
        attempts += 1;
        if (attempts === 1) {
          return HttpResponse.json(
            errorBody("server_error", "Replies are unavailable."),
            { status: 500 },
          );
        }
        return HttpResponse.json(collection([graceReply]));
      }),
    );
    renderPage(<ThreadPage />);

    expect(
      await screen.findByText("Replies are unavailable."),
    ).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));

    expect(await screen.findByText("Looks good.")).toBeInTheDocument();
    expect(attempts).toBe(2);
  });

  it("edits the thread the user wrote and refreshes it", async () => {
    const bodies: unknown[] = [];
    let current = thread;
    server.use(
      ...signInAsAuthor(["replies:create", "threads:update"]),
      http.get(apiUrl("/v1/threads/first-thread"), () =>
        HttpResponse.json(current),
      ),
      http.get(apiUrl("/v1/threads/first-thread/replies"), () =>
        HttpResponse.json(collection([])),
      ),
      http.put(apiUrl("/v1/threads/first-thread"), async ({ request }) => {
        bodies.push(await readBody(request));
        current = makeThread({
          ...thread,
          title: "Renamed thread",
          body: "New body.",
        });
        return HttpResponse.json(current);
      }),
    );
    renderPage(<ThreadPage />);
    await screen.findByRole("heading", { name: "First thread" });

    await userEvent.click(screen.getAllByRole("button", { name: "Edit" })[0]);
    const dialog = await screen.findByRole("dialog", { name: "Edit thread" });
    expect(within(dialog).getByLabelText("Title")).toHaveValue("First thread");
    expect(within(dialog).getByLabelText("Message")).toHaveValue(
      "Hello forum.",
    );
    await userEvent.clear(within(dialog).getByLabelText("Title"));
    await userEvent.type(
      within(dialog).getByLabelText("Title"),
      "Renamed thread",
    );
    await userEvent.clear(within(dialog).getByLabelText("Message"));
    await userEvent.type(within(dialog).getByLabelText("Message"), "New body.");
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Save changes" }),
    );

    expect(await screen.findByText("Thread updated")).toBeInTheDocument();
    expect(bodies).toEqual([{ title: "Renamed thread", body: "New body." }]);
    expect(
      await screen.findByRole("heading", { name: "Renamed thread" }),
    ).toBeVisible();
  });

  it("moves to the new address when a rename changes the thread slug", async () => {
    server.use(
      ...signInAsAuthor(["replies:create", "threads:update"]),
      http.get(apiUrl("/v1/threads/first-thread"), () =>
        HttpResponse.json(thread),
      ),
      http.get(apiUrl("/v1/threads/first-thread/replies"), () =>
        HttpResponse.json(collection([])),
      ),
      http.put(apiUrl("/v1/threads/first-thread"), () =>
        HttpResponse.json(
          makeThread({ ...thread, title: "Renamed", slug: "renamed" }),
        ),
      ),
    );
    renderPage(<ThreadPage />);
    await screen.findByRole("heading", { name: "First thread" });

    await userEvent.click(screen.getAllByRole("button", { name: "Edit" })[0]);
    const dialog = await screen.findByRole("dialog", { name: "Edit thread" });
    await userEvent.clear(within(dialog).getByLabelText("Title"));
    await userEvent.type(within(dialog).getByLabelText("Title"), "Renamed");
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Save changes" }),
    );

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/threads/renamed");
    });
  });

  it("hides thread editing and deleting from users who are neither the author nor moderators", async () => {
    server.use(...signInAsOther(), ...threadHandlers([]));
    renderPage(<ThreadPage />);
    await screen.findByRole("heading", { name: "First thread" });

    expect(
      screen.queryByRole("button", { name: "Edit" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
  });

  it("does not let non-admins edit or delete another user's thread", async () => {
    server.use(
      ...signInAsOther(["threads:update", "threads:delete"]),
      ...threadHandlers([]),
    );
    renderPage(<ThreadPage />);

    await screen.findByRole("heading", { name: "First thread" });
    expect(
      screen.queryByRole("button", { name: "Edit" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
  });

  it("lets administrators edit and delete any thread", async () => {
    server.use(
      ...signIn({
        user: makeUser({ id: 9, username: "admin-other", name: "Admin" }),
        roles: [makeRole({ slug: "admin" })],
      }),
      ...threadHandlers([]),
    );
    renderPage(<ThreadPage />);

    expect(await screen.findByRole("button", { name: "Edit" })).toBeVisible();
    expect(screen.getByRole("button", { name: "Delete" })).toBeVisible();
  });

  it("deletes the thread after confirmation and returns to its channel", async () => {
    const deletes = vi.fn();
    server.use(
      ...signInAsAuthor(["replies:create", "threads:delete"]),
      ...threadHandlers([]),
      http.delete(apiUrl("/v1/threads/first-thread"), () => {
        deletes();
        return new HttpResponse(null, { status: 204 });
      }),
    );
    renderPage(<ThreadPage />);
    await screen.findByRole("heading", { name: "First thread" });

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    const confirm = await screen.findByRole("alertdialog");
    expect(
      within(confirm).getByText(
        "The thread and all of its replies will be removed.",
      ),
    ).toBeInTheDocument();
    await userEvent.click(
      within(confirm).getByRole("button", { name: "Delete" }),
    );

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/channels/general");
    });
    expect(deletes).toHaveBeenCalledTimes(1);
  });

  it("shows the API message when the thread cannot be deleted", async () => {
    server.use(
      ...signInAsAuthor(["replies:create", "threads:delete"]),
      ...threadHandlers([]),
      jsonHandler(
        "delete",
        "/v1/threads/first-thread",
        errorBody("conflict", "The thread is pinned."),
        409,
      ),
    );
    renderPage(<ThreadPage />);
    await screen.findByRole("heading", { name: "First thread" });

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    const confirm = await screen.findByRole("alertdialog");
    await userEvent.click(
      within(confirm).getByRole("button", { name: "Delete" }),
    );

    expect(
      await screen.findByText("The thread is pinned."),
    ).toBeInTheDocument();
    expect(mocks.router.replace).not.toHaveBeenCalled();
  });

  it("shows the error and reloads the thread when it cannot be loaded", async () => {
    let attempts = 0;
    server.use(
      ...signInAsAuthor(),
      http.get(apiUrl("/v1/threads/first-thread"), () => {
        attempts += 1;
        if (attempts === 1) {
          return HttpResponse.json(
            errorBody("not_found", "This thread was removed."),
            { status: 404 },
          );
        }
        return HttpResponse.json(thread);
      }),
      getJson("/v1/threads/first-thread/replies", collection([])),
    );
    renderPage(<ThreadPage />);

    expect(
      await screen.findByText("This thread was removed."),
    ).toBeInTheDocument();
    expect(
      within(screen.getByRole("navigation", { name: "breadcrumb" })).getByText(
        "Thread",
      ),
    ).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));

    expect(
      await screen.findByRole("heading", { name: "First thread" }),
    ).toBeVisible();
    expect(attempts).toBe(2);
  });

  it("renders the page shell without requests when the slug is missing", async () => {
    mocks.router.query = {};
    const requested = vi.fn();
    server.use(
      ...signInAsAuthor(),
      http.all(apiUrl("/v1/*"), () => {
        requested();
        return HttpResponse.json(collection([]));
      }),
    );
    renderPage(<ThreadPage />);

    expect(
      await screen.findByRole("heading", { name: "Thread" }),
    ).toBeVisible();
    expect(requested).not.toHaveBeenCalled();
    expect(
      screen.queryByRole("textbox", { name: "Write a reply" }),
    ).not.toBeInTheDocument();
  });
});
