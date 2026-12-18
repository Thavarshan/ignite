import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ChannelList } from "@/components/forum/channel-list";
import { makeChannel } from "../../../support/fixtures";

interface Props {
  channels?: ReturnType<typeof makeChannel>[];
  error?: unknown;
  loading?: boolean;
  loaded?: boolean;
  searching?: boolean;
  isAdmin?: boolean;
  onRetry?: () => void;
}

function renderList({
  channels = [],
  error = null,
  loading = false,
  loaded = true,
  searching = false,
  isAdmin = false,
  onRetry = vi.fn(),
}: Props = {}) {
  return render(
    <ChannelList
      channels={channels}
      error={error}
      loading={loading}
      loaded={loaded}
      searching={searching}
      isAdmin={isAdmin}
      onRetry={onRetry}
    />,
  );
}

describe("ChannelList", () => {
  it("links each channel card to the channel page", () => {
    renderList({
      channels: [
        makeChannel({ id: 1, name: "General", slug: "general" }),
        makeChannel({ id: 2, name: "Random", slug: "random" }),
      ],
    });

    expect(screen.getByRole("link", { name: /General/ })).toHaveAttribute(
      "href",
      "/channels/general",
    );
    expect(screen.getByRole("link", { name: /Random/ })).toHaveAttribute(
      "href",
      "/channels/random",
    );
  });

  it("shows the channel description and an active time for each card", () => {
    renderList({
      channels: [makeChannel({ description: "Build talk." })],
    });

    expect(screen.getByText("Build talk.")).toBeInTheDocument();
    expect(screen.getByText(/^Active /)).toBeInTheDocument();
  });

  it("uses a placeholder when a channel has no description", () => {
    renderList({ channels: [makeChannel({ description: null })] });

    expect(screen.getByText("No description yet.")).toBeInTheDocument();
  });

  it("shows skeletons while the first load is in progress", () => {
    const { container } = renderList({
      loading: true,
      loaded: false,
    });

    expect(container.querySelectorAll('[data-slot="skeleton"]')).toHaveLength(
      3,
    );
    expect(screen.queryByText("No channels yet")).not.toBeInTheDocument();
  });

  it("shows the channels instead of skeletons when reloading", () => {
    const { container } = renderList({
      channels: [makeChannel({ name: "General" })],
      loading: true,
      loaded: true,
    });

    expect(container.querySelectorAll('[data-slot="skeleton"]')).toHaveLength(
      0,
    );
    expect(screen.getByText("General")).toBeInTheDocument();
  });

  it("shows the error with a retry button, even while loading", async () => {
    const onRetry = vi.fn();
    renderList({
      error: new Error("The channels could not be fetched."),
      loading: true,
      loaded: false,
      onRetry,
    });

    expect(
      screen.getByText("The channels could not be fetched."),
    ).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it("invites administrators to create the first channel", () => {
    renderList({ isAdmin: true });

    expect(screen.getByText("No channels yet")).toBeInTheDocument();
    expect(
      screen.getByText("Create the first channel to start a conversation."),
    ).toBeInTheDocument();
  });

  it("tells other users that no channel exists yet", () => {
    renderList({ isAdmin: false });

    expect(
      screen.getByText("An administrator has not created any channels yet."),
    ).toBeInTheDocument();
  });

  it("says that nothing matched when a search returned no channels", () => {
    renderList({ searching: true, isAdmin: true });

    expect(
      screen.getByText("No channels match your search"),
    ).toBeInTheDocument();
    expect(screen.getByText("Try a different word.")).toBeInTheDocument();
    expect(
      screen.queryByText("Create the first channel to start a conversation."),
    ).not.toBeInTheDocument();
  });
});
