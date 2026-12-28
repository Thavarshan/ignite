import type { ReactNode } from "react";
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
  query?: string;
  onClearSearch?: () => void;
  canCreateChannel?: boolean;
  createAction?: ReactNode;
  onRetry?: () => void;
}

const DEFAULT_PROPS: Required<Props> = {
  channels: [],
  error: null,
  loading: false,
  loaded: true,
  searching: false,
  query: "",
  onClearSearch: vi.fn(),
  canCreateChannel: false,
  createAction: null,
  onRetry: vi.fn(),
};

function renderList(props: Props = {}) {
  return render(<ChannelList {...DEFAULT_PROPS} {...props} />);
}

describe("ChannelList", () => {
  it("links each channel card to the channel page", () => {
    const { container } = renderList({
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
    expect(container.querySelector("svg.lucide-arrow-up-right")).toHaveClass(
      "group-focus-visible:opacity-100",
    );
  });

  it("shows the channel description and an active time for each card", () => {
    renderList({
      channels: [makeChannel({ description: "Build talk." })],
    });

    expect(screen.getByText("Build talk.")).toBeInTheDocument();
    expect(screen.getByText(/^Last active/)).toBeInTheDocument();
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

  it("invites users with channel-create permission to create the first channel", () => {
    renderList({ canCreateChannel: true });

    expect(screen.getByText("No channels yet")).toBeInTheDocument();
    expect(
      screen.getByText("Create the first channel to start a conversation."),
    ).toBeInTheDocument();
  });

  it("tells users without create permission that no channel exists yet", () => {
    renderList({ canCreateChannel: false });

    expect(
      screen.getByText("No channels have been created yet."),
    ).toBeInTheDocument();
  });

  it("shows the search term and a clear action when no channels match", async () => {
    const onClearSearch = vi.fn();
    renderList({
      searching: true,
      query: "  zzz  ",
      canCreateChannel: true,
      onClearSearch,
    });

    expect(
      screen.getByText("No channels match “zzz”"),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Try a different search, or clear it to see all channels."),
    ).toBeInTheDocument();
    expect(
      screen.queryByText("Create the first channel to start a conversation."),
    ).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Clear search" }));
    expect(onClearSearch).toHaveBeenCalledTimes(1);
  });

  it("shows a create action in the empty workspace state", () => {
    renderList({
      canCreateChannel: true,
      createAction: <button>Create channel</button>,
    });

    expect(
      screen.getByRole("button", { name: "Create channel" }),
    ).toBeInTheDocument();
  });
});
