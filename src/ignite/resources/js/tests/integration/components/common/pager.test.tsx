import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { Pager } from "@/components/common/pager";

const PREVIOUS = { name: "Go to previous page" };
const NEXT = { name: "Go to next page" };

describe("Pager", () => {
  it("renders nothing when there is only one partial page", () => {
    const { container } = render(
      <Pager offset={0} limit={20} count={5} onOffsetChange={vi.fn()} />,
    );

    expect(container).toBeEmptyDOMElement();
  });

  it("enables only next on the first full page", async () => {
    const onOffsetChange = vi.fn();
    render(
      <Pager
        offset={0}
        limit={20}
        count={20}
        onOffsetChange={onOffsetChange}
      />,
    );

    expect(screen.getByRole("link", PREVIOUS)).toHaveAttribute(
      "aria-disabled",
      "true",
    );
    expect(screen.getByRole("link", NEXT)).toHaveAttribute(
      "aria-disabled",
      "false",
    );

    await userEvent.click(screen.getByRole("link", NEXT));

    expect(onOffsetChange).toHaveBeenCalledWith(20);
  });

  it("moves back one page when previous is pressed", async () => {
    const onOffsetChange = vi.fn();
    render(
      <Pager
        offset={40}
        limit={20}
        count={3}
        onOffsetChange={onOffsetChange}
      />,
    );

    expect(screen.getByRole("link", PREVIOUS)).toHaveAttribute(
      "aria-disabled",
      "false",
    );
    expect(screen.getByRole("link", NEXT)).toHaveAttribute(
      "aria-disabled",
      "true",
    );

    await userEvent.click(screen.getByRole("link", PREVIOUS));

    expect(onOffsetChange).toHaveBeenCalledWith(20);
  });

  it("never moves before the first row", async () => {
    const onOffsetChange = vi.fn();
    render(
      <Pager
        offset={5}
        limit={20}
        count={20}
        onOffsetChange={onOffsetChange}
      />,
    );

    await userEvent.click(screen.getByRole("link", PREVIOUS));

    expect(onOffsetChange).toHaveBeenCalledWith(0);
  });

  it("does not move past a partial last page", async () => {
    const onOffsetChange = vi.fn();
    render(
      <Pager
        offset={20}
        limit={20}
        count={3}
        onOffsetChange={onOffsetChange}
      />,
    );

    await userEvent.click(screen.getByRole("link", NEXT));

    expect(onOffsetChange).not.toHaveBeenCalled();
  });

  it("does not move on a disabled previous control", async () => {
    const onOffsetChange = vi.fn();
    render(
      <Pager
        offset={0}
        limit={20}
        count={20}
        onOffsetChange={onOffsetChange}
      />,
    );

    await userEvent.click(screen.getByRole("link", PREVIOUS));

    expect(onOffsetChange).not.toHaveBeenCalled();
  });

  it("renders no controls for an exactly full single page", () => {
    const { container } = render(
      <Pager
        offset={0}
        limit={20}
        count={20}
        total={20}
        onOffsetChange={vi.fn()}
      />,
    );

    expect(container).toBeEmptyDOMElement();
  });

  it("disables navigation while a page is loading", () => {
    render(
      <Pager
        offset={20}
        limit={20}
        count={20}
        total={40}
        loading
        onOffsetChange={vi.fn()}
      />,
    );

    expect(screen.getByRole("link", PREVIOUS)).toHaveAttribute(
      "aria-disabled",
      "true",
    );
    expect(screen.getByRole("link", NEXT)).toHaveAttribute(
      "aria-disabled",
      "true",
    );
  });
});
