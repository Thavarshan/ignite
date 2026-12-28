import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { PAGE_SIZE } from "@/components/common/page-size";
import { PagedSection } from "@/components/common/paged-section";

describe("PagedSection", () => {
  it("shows the list above the pager", () => {
    render(
      <PagedSection offset={0} count={PAGE_SIZE} onOffsetChange={vi.fn()}>
        <ul aria-label="Channels">
          <li>General</li>
        </ul>
      </PagedSection>,
    );

    expect(screen.getByRole("list", { name: "Channels" })).toHaveTextContent(
      "General",
    );
    expect(
      screen.getByRole("link", { name: "Go to next page" }),
    ).toBeInTheDocument();
  });

  it("requests the next page using the shared page size", async () => {
    const onOffsetChange = vi.fn();
    render(
      <PagedSection
        offset={0}
        count={PAGE_SIZE}
        onOffsetChange={onOffsetChange}
      >
        <p>Rows</p>
      </PagedSection>,
    );

    await userEvent.click(
      screen.getByRole("link", { name: "Go to next page" }),
    );

    expect(onOffsetChange).toHaveBeenCalledWith(PAGE_SIZE);
  });

  it("requests the previous page from a later offset", async () => {
    const onOffsetChange = vi.fn();
    render(
      <PagedSection
        offset={PAGE_SIZE * 2}
        count={3}
        onOffsetChange={onOffsetChange}
      >
        <p>Rows</p>
      </PagedSection>,
    );

    await userEvent.click(
      screen.getByRole("link", { name: "Go to previous page" }),
    );

    expect(onOffsetChange).toHaveBeenCalledWith(PAGE_SIZE);
  });

  it("hides the pager when there is a single short page", () => {
    render(
      <PagedSection offset={0} count={2} onOffsetChange={vi.fn()}>
        <p>Rows</p>
      </PagedSection>,
    );

    expect(screen.getByText("Rows")).toBeInTheDocument();
    expect(screen.queryByRole("navigation", { name: "pagination" })).toBeNull();
  });

  it("gives its search field a white card surface", () => {
    render(
      <PagedSection
        offset={0}
        count={2}
        onOffsetChange={vi.fn()}
        subject="users"
        query=""
        onQueryChange={vi.fn()}
      >
        <p>Rows</p>
      </PagedSection>,
    );

    expect(
      screen
        .getByRole("textbox", { name: "Search users" })
        .closest('[data-slot="input-group"]'),
    ).toHaveClass("bg-card");
  });
});
