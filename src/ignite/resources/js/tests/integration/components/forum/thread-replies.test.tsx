import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { ThreadReplies } from "@/components/forum/thread-replies";
import { apiUrl, errorBody } from "../../../support/api";
import { makeReply, makeUser } from "../../../support/fixtures";
import { server } from "../../../support/server";
import { TOKEN } from "../../../support/session";
import { deferred, readBody, renderWithToaster } from "./helpers";

const ada = makeUser({ id: 1, name: "Ada Lovelace", username: "ada-lovelace" });
const grace = makeUser({ id: 2, name: "Grace Hopper", username: "grace" });

const mine = makeReply({ id: 10, body: "My reply.", author: ada });
const theirs = makeReply({ id: 11, body: "Their reply.", author: grace });

interface Props {
  replies?: ReturnType<typeof makeReply>[] | undefined;
  error?: unknown;
  userId?: number | undefined;
  isAdmin?: boolean;
  canRead?: boolean;
  canCreate?: boolean;
  canUpdate?: boolean;
  canDelete?: boolean;
  onReload?: () => void;
}

function renderReplies(props: Props = {}) {
  const {
    replies,
    error,
    userId,
    isAdmin,
    canRead,
    canCreate,
    canUpdate,
    canDelete,
    onReload,
  } = {
      replies: [mine, theirs],
      error: null,
      userId: ada.id,
      isAdmin: false,
      canRead: true,
      canCreate: true,
      canUpdate: true,
      canDelete: true,
      onReload: vi.fn(),
      ...props,
    };
  renderWithToaster(
    <ThreadReplies
      token={TOKEN}
      threadSlug="hello"
      authorName="Ada Lovelace"
      authorId={ada.id}
      replies={replies}
      error={error}
      userId={userId}
      isAdmin={isAdmin}
      canRead={canRead}
      canCreate={canCreate}
      canUpdate={canUpdate}
      canDelete={canDelete}
      onReload={onReload}
    />,
  );
  return { onReload };
}

function items() {
  return screen.getAllByRole("listitem");
}

describe("ThreadReplies", () => {
  it("marks a reply that was edited after it was posted", () => {
    renderReplies({
      replies: [
        makeReply({
          id: 20,
          author: ada,
          created_at: "2026-01-01T00:00:00Z",
          updated_at: "2026-01-03T00:00:00Z",
        }),
        makeReply({ id: 21, author: grace }),
      ],
    });

    expect(within(items()[0]).getByText("(edited)")).toBeInTheDocument();
    expect(within(items()[1]).queryByText("(edited)")).not.toBeInTheDocument();
  });

  it("marks replies written by the thread's author", () => {
    renderReplies();

    expect(within(items()[0]).getByText("Author")).toBeInTheDocument();
    expect(within(items()[1]).queryByText("Author")).not.toBeInTheDocument();
  });

  it("posts the reply with Ctrl+Enter", async () => {
    let body: unknown;
    server.use(
      http.post(apiUrl("/v1/threads/hello/replies"), async ({ request }) => {
        body = await readBody(request);
        return HttpResponse.json(makeReply({ body: "Fast one" }), {
          status: 201,
        });
      }),
    );
    const { onReload } = renderReplies();

    await userEvent.type(
      screen.getByRole("textbox", { name: "Write a reply" }),
      "Fast one{Control>}{Enter}{/Control}",
    );

    await waitFor(() => {
      expect(onReload).toHaveBeenCalled();
    });
    expect(body).toEqual({ body: "Fast one" });
  });

  describe("heading", () => {
    it.each([
      ["not loaded", undefined, "Replies"],
      ["empty", [], "Replies"],
      ["one", [mine], "1 reply"],
      ["several", [mine, theirs], "2 replies"],
    ])("for %s replies shows the heading %s", (_label, replies, heading) => {
      renderReplies({ replies });

      expect(
        screen.getByRole("heading", { name: heading }),
      ).toBeInTheDocument();
    });
  });

  describe("listing", () => {
    it("shows each reply with its author linked to their profile", () => {
      renderReplies();

      expect(screen.getByText("My reply.")).toBeInTheDocument();
      expect(screen.getByText("Their reply.")).toBeInTheDocument();
      expect(
        screen.getByRole("link", { name: "Grace Hopper" }),
      ).toHaveAttribute("href", "/users/grace");
      expect(
        screen.getByRole("link", { name: "Ada Lovelace" }),
      ).toHaveAttribute("href", "/users/ada-lovelace");
      expect(screen.getByText("@grace")).toBeInTheDocument();
    });

    it("shows no list when the replies have not arrived", () => {
      renderReplies({ replies: undefined });

      expect(screen.queryAllByRole("listitem")).toHaveLength(0);
    });

    it("shows the error with a retry button instead of the replies", async () => {
      const { onReload } = renderReplies({
        error: new Error("Replies are unavailable."),
      });

      expect(screen.getByText("Replies are unavailable.")).toBeInTheDocument();
      expect(screen.queryAllByRole("listitem")).toHaveLength(0);
      await userEvent.click(screen.getByRole("button", { name: "Try again" }));
      expect(onReload).toHaveBeenCalledTimes(1);
    });

    it("still offers the reply form after an error", () => {
      renderReplies({ error: new Error("Replies are unavailable.") });

      expect(
        screen.getByRole("textbox", { name: "Write a reply" }),
      ).toBeInTheDocument();
    });
  });

  describe("replying", () => {
    it("explains that replying is not allowed when canCreate is false", () => {
      renderReplies({ canCreate: false });

      expect(
        screen.getByText("You cannot reply in this thread."),
      ).toBeInTheDocument();
      expect(
        screen.queryByRole("textbox", { name: "Write a reply" }),
      ).not.toBeInTheDocument();
    });

    it("addresses the composer to the thread author", () => {
      renderReplies();

      expect(
        screen.getByPlaceholderText("Reply to Ada Lovelace"),
      ).toBeInTheDocument();
    });

    it("keeps the post button disabled until the reply has text", async () => {
      renderReplies();
      const post = screen.getByRole("button", { name: "Post reply" });
      expect(post).toBeDisabled();

      await userEvent.type(
        screen.getByRole("textbox", { name: "Write a reply" }),
        "   ",
      );
      expect(post).toBeDisabled();
    });

    it("posts the trimmed reply, clears the draft, and asks for a reload", async () => {
      let sent: unknown;
      let path = "";
      server.use(
        http.post(apiUrl("/v1/threads/hello/replies"), async ({ request }) => {
          sent = await readBody(request);
          path = new URL(request.url).pathname;
          return HttpResponse.json(makeReply({ id: 12 }), { status: 201 });
        }),
      );
      const { onReload } = renderReplies();
      const draft = screen.getByRole("textbox", { name: "Write a reply" });

      await userEvent.type(draft, "  Thanks!  ");
      await userEvent.click(screen.getByRole("button", { name: "Post reply" }));

      await waitFor(() => {
        expect(onReload).toHaveBeenCalledTimes(1);
      });
      expect(path).toBe("/v1/threads/hello/replies");
      expect(sent).toEqual({ body: "Thanks!" });
      expect(draft).toHaveValue("");
    });

    it("disables the post button while the reply is being sent", async () => {
      const gate = deferred();
      server.use(
        http.post(apiUrl("/v1/threads/hello/replies"), async () => {
          await gate.promise;
          return HttpResponse.json(makeReply({ id: 12 }), { status: 201 });
        }),
      );
      const { onReload } = renderReplies();
      await userEvent.type(
        screen.getByRole("textbox", { name: "Write a reply" }),
        "Thanks!",
      );

      await userEvent.click(screen.getByRole("button", { name: "Post reply" }));

      expect(
        await screen.findByRole("button", { name: "Post reply" }),
      ).toBeDisabled();
      gate.resolve();
      await waitFor(() => {
        expect(onReload).toHaveBeenCalledTimes(1);
      });
      expect(screen.getByRole("button", { name: "Post reply" })).toBeDisabled();
    });

    it("keeps the draft and shows the API message when posting fails", async () => {
      server.use(
        http.post(apiUrl("/v1/threads/hello/replies"), () =>
          HttpResponse.json(errorBody("locked", "This thread is locked."), {
            status: 423,
          }),
        ),
      );
      const { onReload } = renderReplies();
      const draft = screen.getByRole("textbox", { name: "Write a reply" });
      await userEvent.type(draft, "Thanks!");

      await userEvent.click(screen.getByRole("button", { name: "Post reply" }));

      expect(
        await screen.findByText("This thread is locked."),
      ).toBeInTheDocument();
      expect(draft).toHaveValue("Thanks!");
      expect(onReload).not.toHaveBeenCalled();
      expect(screen.getByRole("button", { name: "Post reply" })).toBeEnabled();
    });
  });

  describe("permissions", () => {
    it("lets the author edit and delete their own reply but not someone else's", () => {
      renderReplies({ userId: ada.id });
      const [ownItem, otherItem] = items();

      expect(
        within(ownItem).getByRole("button", { name: "Edit" }),
      ).toBeInTheDocument();
      expect(
        within(ownItem).getByRole("button", { name: "Delete" }),
      ).toBeInTheDocument();
      expect(
        within(otherItem).queryByRole("button", { name: "Edit" }),
      ).not.toBeInTheDocument();
      expect(
        within(otherItem).queryByRole("button", { name: "Delete" }),
      ).not.toBeInTheDocument();
    });

    it("shows no edit or delete actions without ownership or permissions", () => {
      renderReplies({
        userId: undefined,
        canUpdate: false,
        canDelete: false,
      });

      expect(
        screen.queryByRole("button", { name: "Edit" }),
      ).not.toBeInTheDocument();
      expect(
        screen.queryByRole("button", { name: "Delete" }),
      ).not.toBeInTheDocument();
    });

    it("does not treat an update permission as permission to edit others' replies", () => {
      renderReplies({ userId: undefined, canUpdate: true, canDelete: false });

      expect(screen.queryByRole("button", { name: "Edit" })).toBeNull();
      expect(screen.queryByRole("button", { name: "Delete" })).toBeNull();
    });

    it("does not treat a delete permission as permission to delete others' replies", () => {
      renderReplies({ userId: undefined, canUpdate: false, canDelete: true });

      expect(screen.queryByRole("button", { name: "Delete" })).toBeNull();
      expect(screen.queryByRole("button", { name: "Edit" })).toBeNull();
    });

    it("allows an administrator to manage any reply", () => {
      renderReplies({ userId: undefined, isAdmin: true });

      expect(screen.getAllByRole("button", { name: "Edit" })).toHaveLength(2);
      expect(screen.getAllByRole("button", { name: "Delete" })).toHaveLength(2);
    });
  });

  describe("editing a reply", () => {
    it("opens the reply in an editor prefilled with its body", async () => {
      renderReplies();
      const [ownItem] = items();

      await userEvent.click(
        within(ownItem).getByRole("button", { name: "Edit" }),
      );

      expect(screen.getByDisplayValue("My reply.")).toBeInTheDocument();
      expect(
        within(ownItem).queryByRole("button", { name: "Edit" }),
      ).not.toBeInTheDocument();
      expect(
        within(ownItem).queryByRole("button", { name: "Delete" }),
      ).not.toBeInTheDocument();
    });

    it("saves the trimmed body, exits the editor, and asks for a reload", async () => {
      let sent: unknown;
      let path = "";
      server.use(
        http.put(apiUrl("/v1/replies/10"), async ({ request }) => {
          sent = await readBody(request);
          path = new URL(request.url).pathname;
          return HttpResponse.json(makeReply({ ...mine, body: "Changed." }));
        }),
      );
      const { onReload } = renderReplies();
      const [ownItem] = items();
      await userEvent.click(
        within(ownItem).getByRole("button", { name: "Edit" }),
      );
      const editor = screen.getByDisplayValue("My reply.");
      await userEvent.clear(editor);
      await userEvent.type(editor, "  Changed.  ");

      await userEvent.click(
        within(ownItem).getByRole("button", { name: "Save" }),
      );

      expect(await screen.findByText("Reply updated")).toBeInTheDocument();
      expect(path).toBe("/v1/replies/10");
      expect(sent).toEqual({ body: "Changed." });
      expect(onReload).toHaveBeenCalledTimes(1);
      expect(screen.queryByDisplayValue("Changed.")).not.toBeInTheDocument();
    });

    it("does not save a blank body", async () => {
      renderReplies();
      const [ownItem] = items();
      await userEvent.click(
        within(ownItem).getByRole("button", { name: "Edit" }),
      );
      await userEvent.clear(screen.getByDisplayValue("My reply."));

      expect(
        within(ownItem).getByRole("button", { name: "Save" }),
      ).toBeDisabled();
    });

    it("discards changes when cancelled", async () => {
      let saved = false;
      server.use(
        http.put(apiUrl("/v1/replies/10"), () => {
          saved = true;
          return HttpResponse.json(mine);
        }),
      );
      renderReplies();
      const [ownItem] = items();
      await userEvent.click(
        within(ownItem).getByRole("button", { name: "Edit" }),
      );
      await userEvent.type(screen.getByDisplayValue("My reply."), " edited");

      await userEvent.click(
        within(ownItem).getByRole("button", { name: "Cancel" }),
      );

      expect(screen.getByText("My reply.")).toBeInTheDocument();
      expect(saved).toBe(false);
    });

    it("disables Save while the change is being saved", async () => {
      const gate = deferred();
      server.use(
        http.put(apiUrl("/v1/replies/10"), async () => {
          await gate.promise;
          return HttpResponse.json(mine);
        }),
      );
      renderReplies();
      const [ownItem] = items();
      await userEvent.click(
        within(ownItem).getByRole("button", { name: "Edit" }),
      );

      await userEvent.click(
        within(ownItem).getByRole("button", { name: "Save" }),
      );

      expect(
        await within(ownItem).findByRole("button", { name: "Save" }),
      ).toBeDisabled();
      gate.resolve();
      expect(await screen.findByText("Reply updated")).toBeInTheDocument();
    });

    it("stays in the editor and shows the API message when saving fails", async () => {
      server.use(
        http.put(apiUrl("/v1/replies/10"), () =>
          HttpResponse.json(
            errorBody("forbidden", "You cannot edit this reply."),
            {
              status: 403,
            },
          ),
        ),
      );
      const { onReload } = renderReplies();
      const [ownItem] = items();
      await userEvent.click(
        within(ownItem).getByRole("button", { name: "Edit" }),
      );
      await userEvent.type(screen.getByDisplayValue("My reply."), " more");

      await userEvent.click(
        within(ownItem).getByRole("button", { name: "Save" }),
      );

      expect(
        await screen.findByText("You cannot edit this reply."),
      ).toBeInTheDocument();
      expect(screen.getByDisplayValue("My reply. more")).toBeInTheDocument();
      expect(onReload).not.toHaveBeenCalled();
      await waitFor(() => {
        expect(
          within(ownItem).getByRole("button", { name: "Save" }),
        ).toBeEnabled();
      });
    });

    it("does not let a non-admin edit a reply they do not own", () => {
      let path = "";
      server.use(
        http.put(apiUrl("/v1/replies/11"), ({ request }) => {
          path = new URL(request.url).pathname;
          return HttpResponse.json(theirs);
        }),
      );
      renderReplies({
        userId: undefined,
        canUpdate: true,
        canDelete: false,
      });
      const [, otherItem] = items();

      expect(
        within(otherItem).queryByRole("button", { name: "Edit" }),
      ).not.toBeInTheDocument();
      expect(path).toBe("");
    });
  });

  describe("deleting a reply", () => {
    it("removes the reply only after the author confirms", async () => {
      let path = "";
      let method = "";
      server.use(
        http.delete(apiUrl("/v1/replies/10"), ({ request }) => {
          path = new URL(request.url).pathname;
          method = request.method;
          return new HttpResponse(null, { status: 204 });
        }),
      );
      const { onReload } = renderReplies();
      const [ownItem] = items();

      await userEvent.click(
        within(ownItem).getByRole("button", { name: "Delete" }),
      );
      const dialog = await screen.findByRole("alertdialog");
      expect(
        within(dialog).getByText("Delete this reply?"),
      ).toBeInTheDocument();
      await userEvent.click(
        within(dialog).getByRole("button", { name: "Cancel" }),
      );
      expect(path).toBe("");

      await userEvent.click(
        within(ownItem).getByRole("button", { name: "Delete" }),
      );
      await userEvent.click(
        within(await screen.findByRole("alertdialog")).getByRole("button", {
          name: "Delete",
        }),
      );

      expect(await screen.findByText("Reply deleted")).toBeInTheDocument();
      expect(path).toBe("/v1/replies/10");
      expect(method).toBe("DELETE");
      expect(onReload).toHaveBeenCalledTimes(1);
    });

    it("shows the API message and does not reload when deleting fails", async () => {
      server.use(
        http.delete(apiUrl("/v1/replies/10"), () =>
          HttpResponse.json(
            errorBody("not_found", "That reply was already removed."),
            {
              status: 404,
            },
          ),
        ),
      );
      const { onReload } = renderReplies();
      const [ownItem] = items();

      await userEvent.click(
        within(ownItem).getByRole("button", { name: "Delete" }),
      );
      await userEvent.click(
        within(await screen.findByRole("alertdialog")).getByRole("button", {
          name: "Delete",
        }),
      );

      expect(
        await screen.findByText("That reply was already removed."),
      ).toBeInTheDocument();
      expect(onReload).not.toHaveBeenCalled();
    });
  });
});
