import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { ChannelDialog } from "@/components/forum/channel-dialog";
import { apiUrl, errorBody } from "../../../support/api";
import { makeChannel } from "../../../support/fixtures";
import { server } from "../../../support/server";
import { TOKEN } from "../../../support/session";
import { deferred, readBody, renderWithToaster } from "./helpers";

function renderDialog(channel?: ReturnType<typeof makeChannel>) {
  const onSaved = vi.fn();
  renderWithToaster(
    <ChannelDialog
      token={TOKEN}
      channel={channel}
      trigger={<button type="button">Open dialog</button>}
      onSaved={onSaved}
    />,
  );
  return { onSaved };
}

async function openDialog() {
  await userEvent.click(screen.getByRole("button", { name: "Open dialog" }));
}

describe("ChannelDialog", () => {
  describe("creating a channel", () => {
    it("opens with empty fields and an unavailable submit button until a name is entered", async () => {
      renderDialog();
      await openDialog();

      expect(
        screen.getByRole("heading", { name: "New channel" }),
      ).toBeInTheDocument();
      expect(screen.getByLabelText("Name")).toHaveValue("");
      expect(screen.getByLabelText("Description")).toHaveValue("");
      const submit = screen.getByRole("button", { name: "Create channel" });
      expect(submit).toBeDisabled();

      await userEvent.type(screen.getByLabelText("Name"), "   ");
      expect(submit).toBeDisabled();
    });

    it("posts the trimmed name and description, then reports the new channel", async () => {
      const created = makeChannel({ id: 7, name: "Random", slug: "random" });
      let sent: unknown;
      let authorization: string | null = null;
      server.use(
        http.post(apiUrl("/v1/channels"), async ({ request }) => {
          sent = await readBody(request);
          authorization = request.headers.get("Authorization");
          return HttpResponse.json(created, { status: 201 });
        }),
      );
      const { onSaved } = renderDialog();
      await openDialog();

      await userEvent.type(screen.getByLabelText("Name"), "  Random  ");
      await userEvent.type(
        screen.getByLabelText("Description"),
        "  Off topic ",
      );
      await userEvent.click(
        screen.getByRole("button", { name: "Create channel" }),
      );

      expect(await screen.findByText("Channel created")).toBeInTheDocument();
      expect(sent).toEqual({ name: "Random", description: "Off topic" });
      expect(authorization).toBe(`Bearer ${TOKEN}`);
      expect(onSaved).toHaveBeenCalledWith(created);
      await waitFor(() => {
        expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
      });
    });

    it("sends a null description when the description is left blank", async () => {
      let sent: unknown;
      server.use(
        http.post(apiUrl("/v1/channels"), async ({ request }) => {
          sent = await readBody(request);
          return HttpResponse.json(makeChannel(), { status: 201 });
        }),
      );
      renderDialog();
      await openDialog();

      await userEvent.type(screen.getByLabelText("Name"), "Random");
      await userEvent.type(screen.getByLabelText("Description"), "   ");
      await userEvent.click(
        screen.getByRole("button", { name: "Create channel" }),
      );

      await screen.findByText("Channel created");
      expect(sent).toEqual({ name: "Random", description: null });
    });

    it("disables the submit button while the request is in flight", async () => {
      const gate = deferred();
      server.use(
        http.post(apiUrl("/v1/channels"), async () => {
          await gate.promise;
          return HttpResponse.json(makeChannel(), { status: 201 });
        }),
      );
      renderDialog();
      await openDialog();
      await userEvent.type(screen.getByLabelText("Name"), "Random");

      await userEvent.click(
        screen.getByRole("button", { name: "Create channel" }),
      );

      expect(
        await screen.findByRole("button", { name: "Create channel" }),
      ).toBeDisabled();
      gate.resolve();
      await screen.findByText("Channel created");
      await waitFor(() => {
        expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
      });
    });

    it("shows the API message in a toast and keeps the dialog open on failure", async () => {
      server.use(
        http.post(apiUrl("/v1/channels"), () =>
          HttpResponse.json(
            errorBody("conflict", "A channel with that name exists.", {
              name: ["has already been taken"],
            }),
            { status: 409 },
          ),
        ),
      );
      const { onSaved } = renderDialog();
      await openDialog();
      await userEvent.type(screen.getByLabelText("Name"), "General");

      await userEvent.click(
        screen.getByRole("button", { name: "Create channel" }),
      );

      expect(
        await screen.findByText("A channel with that name exists."),
      ).toBeInTheDocument();
      expect(onSaved).not.toHaveBeenCalled();
      expect(screen.getByRole("dialog")).toBeInTheDocument();
      expect(
        screen.getByRole("button", { name: "Create channel" }),
      ).toBeEnabled();
    });

    it("shows a generic toast when the request cannot reach the API", async () => {
      server.use(http.post(apiUrl("/v1/channels"), () => HttpResponse.error()));
      renderDialog();
      await openDialog();
      await userEvent.type(screen.getByLabelText("Name"), "Random");

      await userEvent.click(
        screen.getByRole("button", { name: "Create channel" }),
      );

      expect(
        await screen.findByText(
          "Unable to reach the API. Make sure the server is running and try again.",
        ),
      ).toBeInTheDocument();
    });

    it("closes without sending a request when Cancel is pressed", async () => {
      renderDialog();
      await openDialog();
      await userEvent.type(screen.getByLabelText("Name"), "Random");

      await userEvent.click(screen.getByRole("button", { name: "Cancel" }));

      await waitFor(() => {
        expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
      });
    });
  });

  describe("editing a channel", () => {
    it("is prefilled with the channel and sends an update to its slug", async () => {
      const channel = makeChannel({
        id: 3,
        name: "Engineering",
        slug: "engineering",
        description: "Build talk.",
      });
      const updated = { ...channel, name: "Platform" };
      let sent: unknown;
      server.use(
        http.put(apiUrl("/v1/channels/engineering"), async ({ request }) => {
          sent = await readBody(request);
          return HttpResponse.json(updated);
        }),
      );
      const { onSaved } = renderDialog(channel);
      await openDialog();

      expect(
        screen.getByRole("heading", { name: "Edit channel" }),
      ).toBeInTheDocument();
      expect(screen.getByLabelText("Name")).toHaveValue("Engineering");
      expect(screen.getByLabelText("Description")).toHaveValue("Build talk.");

      await userEvent.clear(screen.getByLabelText("Name"));
      await userEvent.type(screen.getByLabelText("Name"), "Platform");
      await userEvent.click(
        screen.getByRole("button", { name: "Save changes" }),
      );

      expect(await screen.findByText("Channel updated")).toBeInTheDocument();
      expect(sent).toEqual({ name: "Platform", description: "Build talk." });
      expect(onSaved).toHaveBeenCalledWith(updated);
    });

    it("clears the description to null when it is emptied", async () => {
      const channel = makeChannel({
        slug: "general",
        description: "Everything else.",
      });
      let sent: unknown;
      server.use(
        http.put(apiUrl("/v1/channels/general"), async ({ request }) => {
          sent = await readBody(request);
          return HttpResponse.json(channel);
        }),
      );
      renderDialog(channel);
      await openDialog();

      await userEvent.clear(screen.getByLabelText("Description"));
      await userEvent.click(
        screen.getByRole("button", { name: "Save changes" }),
      );

      await screen.findByText("Channel updated");
      expect(sent).toEqual({ name: "General", description: null });
    });

    it("starts with an empty description when the channel has none", async () => {
      renderDialog(makeChannel({ description: null }));
      await openDialog();

      expect(screen.getByLabelText("Description")).toHaveValue("");
    });

    it("discards unsaved edits when the dialog is cancelled and reopened", async () => {
      renderDialog(makeChannel({ name: "General" }));
      await openDialog();
      await userEvent.type(screen.getByLabelText("Name"), " draft");
      await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
      await waitFor(() => {
        expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
      });

      await openDialog();

      expect(screen.getByLabelText("Name")).toHaveValue("General");
    });

    it("keeps the typed values and shows the API message when the update fails", async () => {
      server.use(
        http.put(apiUrl("/v1/channels/general"), () =>
          HttpResponse.json(errorBody("forbidden", "Admins only."), {
            status: 403,
          }),
        ),
      );
      const { onSaved } = renderDialog(makeChannel({ slug: "general" }));
      await openDialog();
      await userEvent.type(screen.getByLabelText("Name"), " 2");

      await userEvent.click(
        screen.getByRole("button", { name: "Save changes" }),
      );

      expect(await screen.findByText("Admins only.")).toBeInTheDocument();
      expect(onSaved).not.toHaveBeenCalled();
      expect(screen.getByLabelText("Name")).toHaveValue("General 2");
    });
  });
});
