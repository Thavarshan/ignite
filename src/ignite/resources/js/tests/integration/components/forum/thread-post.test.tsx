import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ThreadPost } from "@/components/forum/thread-post";
import { makeThread, makeUser } from "../../../support/fixtures";

interface Props {
  thread?: ReturnType<typeof makeThread>;
  canDelete?: boolean;
  deleting?: boolean;
  onDelete?: () => Promise<void>;
}

function renderPost({
  thread = makeThread(),
  canDelete = false,
  deleting = false,
  onDelete = vi.fn(() => Promise.resolve()),
}: Props = {}) {
  return render(
    <ThreadPost
      thread={thread}
      canDelete={canDelete}
      deleting={deleting}
      onDelete={onDelete}
    />,
  );
}

describe("ThreadPost", () => {
  it("estimates the reading time and offers to copy a link", () => {
    renderPost({ thread: makeThread({ body: "word ".repeat(450) }) });

    expect(screen.getByText(/2 min read/)).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Copy link" }),
    ).toBeInTheDocument();
  });

  it("marks a post that was edited later, and not one that was not", () => {
    const { unmount } = renderPost({
      thread: makeThread({
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-02T00:00:00Z",
      }),
    });
    expect(screen.getByText(/edited/)).toBeInTheDocument();
    unmount();

    renderPost({
      thread: makeThread({
        created_at: "2026-01-01T00:00:00Z",
        updated_at: "2026-01-01T00:00:10Z",
      }),
    });
    expect(screen.queryByText(/edited/)).not.toBeInTheDocument();
  });

  it("shows the body, the author with a link to their profile, and the time", () => {
    const { container } = renderPost({
      thread: makeThread({
        body: "Line one.\nLine two.",
        author: makeUser({ name: "Grace Hopper", username: "grace" }),
      }),
    });

    expect(screen.getByRole("link", { name: "Grace Hopper" })).toHaveAttribute(
      "href",
      "/users/grace",
    );
    expect(screen.getByText("@grace")).toBeInTheDocument();
    expect(screen.getByText(/Line one\./)).toHaveClass("whitespace-pre-wrap");
    expect(screen.getByText(/Line two\./)).toBeInTheDocument();
    expect(container.querySelector("time")).toHaveAttribute(
      "datetime",
      "2026-01-02T03:04:05.000Z",
    );
  });

  it("shows the assignee when the thread is assigned", () => {
    renderPost({
      thread: makeThread({ assigned_to: makeUser({ name: "Linus Torvalds" }) }),
    });

    expect(screen.getByText("With Linus Torvalds")).toBeInTheDocument();
  });

  it("hides the delete action from users who cannot delete the thread", () => {
    renderPost({ canDelete: false });

    expect(
      screen.queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
  });

  it("deletes the thread only after the user confirms", async () => {
    const onDelete = vi.fn(() => Promise.resolve());
    renderPost({ canDelete: true, onDelete });

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    const dialog = await screen.findByRole("alertdialog");
    expect(within(dialog).getByText("Delete this thread?")).toBeInTheDocument();
    expect(
      within(dialog).getByText(
        "The thread and all of its replies will be removed.",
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

  it("disables the confirmation while the delete is pending", async () => {
    renderPost({ canDelete: true, deleting: true });

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    const dialog = await screen.findByRole("alertdialog");

    expect(
      within(dialog).getByRole("button", { name: "Cancel" }),
    ).toBeDisabled();
    expect(
      within(dialog).getByRole("button", { name: "Delete" }),
    ).toBeDisabled();
  });
});
