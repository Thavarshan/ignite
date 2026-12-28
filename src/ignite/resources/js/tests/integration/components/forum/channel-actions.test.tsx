import { screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { ChannelActions } from "@/components/forum/channel-actions";
import { apiUrl } from "../../../support/api";
import { makeChannel, makeThread } from "../../../support/fixtures";
import { server } from "../../../support/server";
import { TOKEN } from "../../../support/session";
import { renderWithToaster } from "./helpers";

interface Props {
  slug?: string;
  channel?: ReturnType<typeof makeChannel>;
  canEdit?: boolean;
  canDelete?: boolean;
  canStartThread?: boolean;
  deleting?: boolean;
}

function renderActions(props: Props = {}) {
  const { slug, channel, canEdit, canDelete, canStartThread, deleting } = {
    slug: "general",
    channel: makeChannel(),
    canEdit: false,
    canDelete: false,
    canStartThread: false,
    deleting: false,
    ...props,
  };
  const callbacks = {
    onChannelSaved: vi.fn(),
    onDelete: vi.fn(() => Promise.resolve()),
    onThreadSaved: vi.fn(),
  };
  renderWithToaster(
    <ChannelActions
      token={TOKEN}
      slug={slug}
      channel={channel}
      canEdit={canEdit}
      canDelete={canDelete}
      canStartThread={canStartThread}
      deleting={deleting}
      {...callbacks}
    />,
  );
  return callbacks;
}

describe("ChannelActions", () => {
  it("shows no actions to a user who cannot manage or post", () => {
    renderActions();

    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  it("shows only the channel actions the user is allowed to perform", () => {
    renderActions({ canStartThread: true });

    expect(
      screen.queryByRole("button", { name: "Edit" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Start a thread" }),
    ).toBeInTheDocument();
  });

  it("shows edit and delete independently of thread-creation permission", () => {
    renderActions({ canEdit: true, canDelete: true });

    expect(screen.getByRole("button", { name: "Edit" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Delete" })).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Start a thread" }),
    ).not.toBeInTheDocument();
  });

  it("hides edit and delete when the channel has not loaded", () => {
    renderActions({ canEdit: true, canDelete: true, channel: undefined });

    expect(
      screen.queryByRole("button", { name: "Edit" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
  });

  it("hides start-a-thread when the channel slug is empty", () => {
    renderActions({ canStartThread: true, slug: "" });

    expect(
      screen.queryByRole("button", { name: "Start a thread" }),
    ).not.toBeInTheDocument();
  });

  it("opens the channel editor for users with channel-update permission", async () => {
    server.use(
      http.put(apiUrl("/v1/channels/general"), () =>
        HttpResponse.json(makeChannel({ name: "Announcements" })),
      ),
    );
    const { onChannelSaved } = renderActions({ canEdit: true });

    await userEvent.click(screen.getByRole("button", { name: "Edit" }));
    expect(
      await screen.findByRole("heading", { name: "Edit channel" }),
    ).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Save changes" }));

    expect(await screen.findByText("Channel updated")).toBeInTheDocument();
    expect(onChannelSaved).toHaveBeenCalledTimes(1);
  });

  it("deletes the channel only after the user confirms", async () => {
    const { onDelete } = renderActions({ canDelete: true });

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    const dialog = await screen.findByRole("alertdialog");
    expect(
      within(dialog).getByText("Delete this channel?"),
    ).toBeInTheDocument();
    expect(
      within(dialog).getByText(
        "The channel and every thread in it will be removed. This cannot be undone.",
      ),
    ).toBeInTheDocument();

    await userEvent.click(
      within(dialog).getByRole("button", { name: "Cancel" }),
    );
    expect(onDelete).not.toHaveBeenCalled();

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    await userEvent.click(
      within(await screen.findByRole("alertdialog")).getByRole("button", {
        name: "Delete",
      }),
    );
    expect(onDelete).toHaveBeenCalledTimes(1);
  });

  it("disables the delete confirmation while a delete is pending", async () => {
    renderActions({ canDelete: true, deleting: true });

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    const dialog = await screen.findByRole("alertdialog");

    expect(
      within(dialog).getByRole("button", { name: "Cancel" }),
    ).toBeDisabled();
    expect(
      within(dialog).getByRole("button", { name: "Delete" }),
    ).toBeDisabled();
  });

  it("starts a thread in the channel and reports it", async () => {
    const thread = makeThread({ slug: "hello", title: "Hello" });
    let requestedPath = "";
    server.use(
      http.post(apiUrl("/v1/channels/general/threads"), ({ request }) => {
        requestedPath = new URL(request.url).pathname;
        return HttpResponse.json(thread, { status: 201 });
      }),
    );
    const { onThreadSaved } = renderActions({
      canStartThread: true,
      slug: "general",
    });

    await userEvent.click(
      screen.getByRole("button", { name: "Start a thread" }),
    );
    await userEvent.type(await screen.findByLabelText("Title"), "Hello");
    await userEvent.type(screen.getByLabelText("Message"), "Say hi.");
    await userEvent.click(screen.getByRole("button", { name: "Post thread" }));

    expect(await screen.findByText("Thread started")).toBeInTheDocument();
    expect(requestedPath).toBe("/v1/channels/general/threads");
    expect(onThreadSaved).toHaveBeenCalledWith(thread);
  });
});
