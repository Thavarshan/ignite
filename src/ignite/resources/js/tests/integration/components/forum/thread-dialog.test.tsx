import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { ThreadDialog } from "@/components/forum/thread-dialog";
import { apiUrl, errorBody } from "../../../support/api";
import { makeThread } from "../../../support/fixtures";
import { server } from "../../../support/server";
import { TOKEN } from "../../../support/session";
import { deferred, readBody, renderWithToaster } from "./helpers";

function renderDialog(thread?: ReturnType<typeof makeThread>) {
  const onSaved = vi.fn();
  renderWithToaster(
    <ThreadDialog
      token={TOKEN}
      channelSlug="general"
      thread={thread}
      trigger={<button type="button">Open dialog</button>}
      onSaved={onSaved}
    />,
  );
  return { onSaved };
}

async function openDialog() {
  await userEvent.click(screen.getByRole("button", { name: "Open dialog" }));
}

describe("ThreadDialog", () => {
  describe("starting a thread", () => {
    it("opens empty and keeps the submit button disabled until title and message are filled", async () => {
      renderDialog();
      await openDialog();

      expect(
        screen.getByRole("heading", { name: "Start a thread" }),
      ).toBeInTheDocument();
      const submit = screen.getByRole("button", { name: "Post thread" });
      expect(submit).toBeDisabled();

      await userEvent.type(screen.getByLabelText("Title"), "A title");
      expect(submit).toBeDisabled();

      await userEvent.type(screen.getByLabelText("Message"), "   ");
      expect(submit).toBeDisabled();
    });

    it("posts the trimmed title and message to the channel and reports the thread", async () => {
      const created = makeThread({ slug: "hello", title: "Hello" });
      let sent: unknown;
      let path = "";
      server.use(
        http.post(
          apiUrl("/v1/channels/general/threads"),
          async ({ request }) => {
            sent = await readBody(request);
            path = new URL(request.url).pathname;
            return HttpResponse.json(created, { status: 201 });
          },
        ),
      );
      const { onSaved } = renderDialog();
      await openDialog();

      await userEvent.type(screen.getByLabelText("Title"), "  Hello  ");
      await userEvent.type(screen.getByLabelText("Message"), "  Say hi.\n");
      await userEvent.click(
        screen.getByRole("button", { name: "Post thread" }),
      );

      expect(await screen.findByText("Thread started")).toBeInTheDocument();
      expect(path).toBe("/v1/channels/general/threads");
      expect(sent).toEqual({ title: "Hello", body: "Say hi." });
      expect(onSaved).toHaveBeenCalledWith(created);
      await waitFor(() => {
        expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
      });
    });

    it("disables the submit button while the thread is being posted", async () => {
      const gate = deferred();
      server.use(
        http.post(apiUrl("/v1/channels/general/threads"), async () => {
          await gate.promise;
          return HttpResponse.json(makeThread(), { status: 201 });
        }),
      );
      renderDialog();
      await openDialog();
      await userEvent.type(screen.getByLabelText("Title"), "Hello");
      await userEvent.type(screen.getByLabelText("Message"), "Say hi.");

      await userEvent.click(
        screen.getByRole("button", { name: "Post thread" }),
      );

      expect(
        await screen.findByRole("button", { name: "Post thread" }),
      ).toBeDisabled();
      gate.resolve();
      await screen.findByText("Thread started");
    });

    it("keeps the dialog open and shows the API message when posting fails", async () => {
      server.use(
        http.post(apiUrl("/v1/channels/general/threads"), () =>
          HttpResponse.json(
            errorBody("validation_failed", "The title is too long.", {
              title: ["is too long"],
            }),
            { status: 422 },
          ),
        ),
      );
      const { onSaved } = renderDialog();
      await openDialog();
      await userEvent.type(screen.getByLabelText("Title"), "Hello");
      await userEvent.type(screen.getByLabelText("Message"), "Say hi.");

      await userEvent.click(
        screen.getByRole("button", { name: "Post thread" }),
      );

      expect(
        await screen.findByText("The title is too long."),
      ).toBeInTheDocument();
      expect(onSaved).not.toHaveBeenCalled();
      expect(screen.getByLabelText("Title")).toHaveValue("Hello");
      expect(screen.getByLabelText("Message")).toHaveValue("Say hi.");
      expect(screen.getByRole("button", { name: "Post thread" })).toBeEnabled();
    });

    it("discards a draft when the dialog is cancelled and reopened", async () => {
      renderDialog();
      await openDialog();
      await userEvent.type(screen.getByLabelText("Title"), "Draft");
      await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
      await waitFor(() => {
        expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
      });

      await openDialog();

      expect(screen.getByLabelText("Title")).toHaveValue("");
    });
  });

  describe("editing a thread", () => {
    it("is prefilled with the thread and sends an update to its slug", async () => {
      const thread = makeThread({
        slug: "hello",
        title: "Hello",
        body: "Say hi.",
      });
      const updated = { ...thread, title: "Hello again" };
      let sent: unknown;
      let path = "";
      server.use(
        http.put(apiUrl("/v1/threads/hello"), async ({ request }) => {
          sent = await readBody(request);
          path = new URL(request.url).pathname;
          return HttpResponse.json(updated);
        }),
      );
      const { onSaved } = renderDialog(thread);
      await openDialog();

      expect(
        screen.getByRole("heading", { name: "Edit thread" }),
      ).toBeInTheDocument();
      expect(screen.getByLabelText("Title")).toHaveValue("Hello");
      expect(screen.getByLabelText("Message")).toHaveValue("Say hi.");

      await userEvent.type(screen.getByLabelText("Title"), " again");
      await userEvent.click(
        screen.getByRole("button", { name: "Save changes" }),
      );

      expect(await screen.findByText("Thread updated")).toBeInTheDocument();
      expect(path).toBe("/v1/threads/hello");
      expect(sent).toEqual({ title: "Hello again", body: "Say hi." });
      expect(onSaved).toHaveBeenCalledWith(updated);
    });

    it("shows the API message when the update fails", async () => {
      server.use(
        http.put(apiUrl("/v1/threads/hello"), () =>
          HttpResponse.json(errorBody("forbidden", "You cannot edit this."), {
            status: 403,
          }),
        ),
      );
      const { onSaved } = renderDialog(makeThread({ slug: "hello" }));
      await openDialog();

      await userEvent.click(
        screen.getByRole("button", { name: "Save changes" }),
      );

      expect(
        await screen.findByText("You cannot edit this."),
      ).toBeInTheDocument();
      expect(onSaved).not.toHaveBeenCalled();
    });
  });
});
