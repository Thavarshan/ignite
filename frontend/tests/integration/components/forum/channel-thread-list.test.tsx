import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ChannelThreadList } from "@/components/forum/channel-thread-list";
import { PAGE_SIZE } from "@/components/common/page-size";
import { makeThread, makeUser } from "../../../support/fixtures";

interface Props {
  error?: unknown;
  loading?: boolean;
  threads?: ReturnType<typeof makeThread>[];
  offset?: number;
  onOffsetChange?: (offset: number) => void;
  onRetry?: () => void;
}

function renderList(props: Props = {}) {
  const { error, loading, threads, offset, onOffsetChange, onRetry } = {
    error: null,
    loading: false,
    threads: [],
    offset: 0,
    onOffsetChange: vi.fn(),
    onRetry: vi.fn(),
    ...props,
  };
  return render(
    <ChannelThreadList
      error={error}
      loading={loading}
      threads={threads}
      offset={offset}
      onOffsetChange={onOffsetChange}
      onRetry={onRetry}
    />,
  );
}

function fullPage() {
  return Array.from({ length: PAGE_SIZE }, (_, index) =>
    makeThread({ id: index + 1, slug: `thread-${index + 1}` }),
  );
}

function titles(): string[] {
  return screen
    .getAllByRole("listitem")
    .map((item) => within(item).getAllByRole("link")[0].textContent);
}

describe("ChannelThreadList", () => {
  it("sorts the page by latest activity, oldest, or title", async () => {
    renderList({
      threads: [
        makeThread({
          id: 1,
          slug: "b",
          title: "Beta",
          updated_at: "2026-01-02T00:00:00Z",
        }),
        makeThread({
          id: 2,
          slug: "c",
          title: "Charlie",
          updated_at: "2026-01-03T00:00:00Z",
        }),
        makeThread({
          id: 3,
          slug: "a",
          title: "Alpha",
          updated_at: "2026-01-01T00:00:00Z",
        }),
      ],
    });

    expect(titles()).toEqual(["Charlie", "Beta", "Alpha"]);

    await userEvent.click(screen.getByRole("radio", { name: "Oldest" }));
    expect(titles()).toEqual(["Alpha", "Beta", "Charlie"]);

    await userEvent.click(screen.getByRole("radio", { name: "Title" }));
    expect(titles()).toEqual(["Alpha", "Beta", "Charlie"]);

    await userEvent.click(screen.getByRole("radio", { name: "Latest" }));
    expect(titles()).toEqual(["Charlie", "Beta", "Alpha"]);
  });

  it("filters the page by title or author and explains an empty result", async () => {
    renderList({
      threads: [
        makeThread({
          id: 1,
          slug: "r",
          title: "Refund help",
          author: makeUser({ name: "Ada Lovelace", username: "ada" }),
        }),
        makeThread({
          id: 2,
          slug: "l",
          title: "Login bug",
          author: makeUser({ name: "Grace Hopper", username: "grace" }),
        }),
      ],
    });
    const search = screen.getByRole("textbox", { name: "Search threads" });

    await userEvent.type(search, "grace");
    expect(titles()).toEqual(["Login bug"]);

    await userEvent.clear(search);
    await userEvent.type(search, "refund");
    expect(titles()).toEqual(["Refund help"]);

    await userEvent.clear(search);
    await userEvent.type(search, "zzz");
    expect(
      screen.getByText("No threads match your search"),
    ).toBeInTheDocument();
  });

  it("lists each thread with a link, its author, and the last activity time", () => {
    const { container } = renderList({
      threads: [
        makeThread({
          id: 1,
          slug: "hello",
          title: "Hello there",
          author: makeUser({
            name: "Grace Hopper",
            username: "grace",
          }),
        }),
      ],
    });

    expect(screen.getByRole("link", { name: "Hello there" })).toHaveAttribute(
      "href",
      "/threads/hello",
    );
    expect(screen.getByRole("link", { name: "Grace Hopper" })).toHaveAttribute(
      "href",
      "/users/grace",
    );
    expect(screen.getByText("@grace")).toBeInTheDocument();
    expect(container.querySelector("time")).toHaveAttribute(
      "datetime",
      "2026-01-02T03:04:05.000Z",
    );
  });

  it("shows who a thread is assigned to", () => {
    renderList({
      threads: [
        makeThread({
          assigned_to: makeUser({ name: "Linus Torvalds" }),
        }),
      ],
    });

    expect(screen.getByText("With Linus Torvalds")).toBeInTheDocument();
  });

  it("omits the assignee badge when a thread is unassigned", () => {
    renderList({ threads: [makeThread({ assigned_to: null })] });

    expect(screen.queryByText(/^With /)).not.toBeInTheDocument();
  });

  it("shows skeleton rows during the first load", () => {
    const { container } = renderList({ loading: true, threads: undefined });

    expect(container.querySelectorAll('[data-slot="skeleton"]')).toHaveLength(
      4,
    );
    expect(screen.queryByRole("list")).not.toBeInTheDocument();
  });

  it("keeps showing the rows while a later load is in progress", () => {
    renderList({
      loading: true,
      threads: [makeThread({ title: "Still here" })],
    });

    expect(screen.getByText("Still here")).toBeInTheDocument();
  });

  it("shows the empty state when there are no threads", () => {
    renderList({ threads: [] });

    expect(screen.getByText("The first word is yours")).toBeInTheDocument();
    expect(
      screen.getByText(
        "No threads here yet. Start one and the conversation begins.",
      ),
    ).toBeInTheDocument();
    expect(screen.queryByRole("list")).not.toBeInTheDocument();
  });

  it("shows the empty state when the threads have not arrived yet", () => {
    renderList({ threads: undefined });

    expect(screen.getByText("The first word is yours")).toBeInTheDocument();
  });

  it("shows the error with a retry button instead of the list", async () => {
    const onRetry = vi.fn();
    renderList({
      error: new Error("Threads are unavailable."),
      loading: true,
      threads: [makeThread({ title: "Hidden" })],
      onRetry,
    });

    expect(screen.getByText("Threads are unavailable.")).toBeInTheDocument();
    expect(screen.queryByText("Hidden")).not.toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(onRetry).toHaveBeenCalledTimes(1);
  });

  it("does not show a pager for a short first page", () => {
    renderList({ threads: [makeThread()] });

    expect(
      screen.queryByRole("link", { name: "Go to next page" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Go to previous page" }),
    ).not.toBeInTheDocument();
  });

  it("pages forward when a full page was received", async () => {
    const onOffsetChange = vi.fn();
    renderList({ threads: fullPage(), onOffsetChange });

    const next = screen.getByRole("link", { name: "Go to next page" });
    expect(next).toHaveAttribute("aria-disabled", "false");
    expect(
      screen.getByRole("link", { name: "Go to previous page" }),
    ).toHaveAttribute("aria-disabled", "true");

    await userEvent.click(next);
    expect(onOffsetChange).toHaveBeenCalledWith(PAGE_SIZE);
  });

  it("pages back one page from a later page", async () => {
    const onOffsetChange = vi.fn();
    renderList({
      threads: [makeThread()],
      offset: PAGE_SIZE * 2,
      onOffsetChange,
    });

    await userEvent.click(
      screen.getByRole("link", { name: "Go to previous page" }),
    );

    expect(onOffsetChange).toHaveBeenCalledWith(PAGE_SIZE);
  });

  it("does not go before the first page", async () => {
    const onOffsetChange = vi.fn();
    renderList({
      threads: fullPage(),
      offset: 5,
      onOffsetChange,
    });

    await userEvent.click(
      screen.getByRole("link", { name: "Go to previous page" }),
    );

    expect(onOffsetChange).toHaveBeenCalledWith(0);
  });

  it("ignores next when the last page was short", async () => {
    const onOffsetChange = vi.fn();
    renderList({ threads: [makeThread()], offset: PAGE_SIZE, onOffsetChange });

    const pager = screen.getByRole("navigation", { name: "pagination" });
    await userEvent.click(
      within(pager).getByRole("link", { name: "Go to next page" }),
    );

    expect(onOffsetChange).not.toHaveBeenCalled();
  });
});
