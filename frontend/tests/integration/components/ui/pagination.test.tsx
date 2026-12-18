import { createRef, useState } from "react";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import {
  Pagination,
  PaginationContent,
  PaginationEllipsis,
  PaginationItem,
  PaginationLink,
  PaginationNext,
  PaginationPrevious,
} from "@/components/ui/pagination";

function Pager({
  page,
  onPageChange,
}: {
  page: number;
  onPageChange: (page: number) => void;
}) {
  return (
    <Pagination>
      <PaginationContent>
        <PaginationItem>
          <PaginationPrevious
            href={`?page=${page - 1}`}
            onClick={(event) => {
              event.preventDefault();
              onPageChange(page - 1);
            }}
          />
        </PaginationItem>
        {[1, 2, 3].map((number) => (
          <PaginationItem key={number}>
            <PaginationLink
              href={`?page=${number}`}
              isActive={number === page}
              onClick={(event) => {
                event.preventDefault();
                onPageChange(number);
              }}
            >
              {number}
            </PaginationLink>
          </PaginationItem>
        ))}
        <PaginationItem>
          <PaginationEllipsis />
        </PaginationItem>
        <PaginationItem>
          <PaginationNext
            href={`?page=${page + 1}`}
            onClick={(event) => {
              event.preventDefault();
              onPageChange(page + 1);
            }}
          />
        </PaginationItem>
      </PaginationContent>
    </Pagination>
  );
}

describe("Pagination", () => {
  it("renders a labelled navigation landmark with a list of items", () => {
    render(<Pager page={1} onPageChange={vi.fn()} />);

    const nav = screen.getByRole("navigation", { name: "pagination" });
    expect(nav).toHaveAttribute("data-slot", "pagination");
    const list = within(nav).getByRole("list");
    expect(list).toHaveAttribute("data-slot", "pagination-content");
    expect(within(list).getAllByRole("listitem")).toHaveLength(6);
  });

  it("renders page links as anchors with the link slot", () => {
    render(<Pager page={1} onPageChange={vi.fn()} />);

    const link = screen.getByRole("link", { name: "2" });
    expect(link.tagName).toBe("A");
    expect(link).toHaveAttribute("href", "?page=2");
    expect(link).toHaveAttribute("data-slot", "pagination-link");
    expect(link).toHaveAttribute("data-active", "false");
    expect(link).not.toHaveAttribute("aria-current");
  });

  it("marks the active page with aria-current and the outline style", () => {
    render(<Pager page={2} onPageChange={vi.fn()} />);

    const active = screen.getByRole("link", { name: "2" });
    expect(active).toHaveAttribute("aria-current", "page");
    expect(active).toHaveAttribute("data-active", "true");
    expect(active).toHaveAttribute("data-variant", "outline");

    const inactive = screen.getByRole("link", { name: "1" });
    expect(inactive).toHaveAttribute("data-variant", "ghost");
  });

  it("reports the clicked page number", async () => {
    const onPageChange = vi.fn();
    render(<Pager page={1} onPageChange={onPageChange} />);

    await userEvent.click(screen.getByRole("link", { name: "3" }));

    expect(onPageChange).toHaveBeenCalledWith(3);
  });

  it("moves to the previous and next pages from the labelled controls", async () => {
    const onPageChange = vi.fn();
    render(<Pager page={2} onPageChange={onPageChange} />);

    const previous = screen.getByRole("link", { name: "Go to previous page" });
    const next = screen.getByRole("link", { name: "Go to next page" });

    await userEvent.click(previous);
    expect(onPageChange).toHaveBeenLastCalledWith(1);

    await userEvent.click(next);
    expect(onPageChange).toHaveBeenLastCalledWith(3);
  });

  it("renders the Previous and Next text and their chevron icons", () => {
    const { container } = render(<Pager page={1} onPageChange={vi.fn()} />);

    const previous = screen.getByRole("link", { name: "Go to previous page" });
    expect(previous).toHaveAttribute("data-size", "default");
    expect(previous).toHaveTextContent("Previous");
    expect(previous.querySelector("svg")).toBeInTheDocument();

    const next = screen.getByRole("link", { name: "Go to next page" });
    expect(next).toHaveTextContent("Next");
    expect(next.querySelector("svg")).toBeInTheDocument();
    expect(container.querySelectorAll("svg").length).toBeGreaterThanOrEqual(2);
  });

  it("shows the ellipsis with a screen-reader label", () => {
    const { container } = render(<Pager page={1} onPageChange={vi.fn()} />);

    const ellipsis = container.querySelector(
      '[data-slot="pagination-ellipsis"]',
    );
    expect(ellipsis).toHaveAttribute("aria-hidden", "true");
    expect(ellipsis?.querySelector("svg")).toBeInTheDocument();
    expect(screen.getByText("More pages")).toHaveClass("sr-only");
  });

  it("uses custom text for Previous and Next", () => {
    render(
      <Pagination>
        <PaginationContent>
          <PaginationItem>
            <PaginationPrevious href="#" text="Back" />
          </PaginationItem>
          <PaginationItem>
            <PaginationNext href="#" text="Forward" />
          </PaginationItem>
        </PaginationContent>
      </Pagination>,
    );

    expect(
      screen.getByRole("link", { name: "Go to previous page" }),
    ).toHaveTextContent("Back");
    expect(
      screen.getByRole("link", { name: "Go to next page" }),
    ).toHaveTextContent("Forward");
  });

  it("lets a consumer override the aria-label of previous and next", () => {
    render(
      <Pagination>
        <PaginationContent>
          <PaginationItem>
            <PaginationPrevious href="#" aria-label="Earlier" />
          </PaginationItem>
        </PaginationContent>
      </Pagination>,
    );

    expect(screen.getByRole("link", { name: "Earlier" })).toBeInTheDocument();
  });

  it("supports a size override and class names on the link", () => {
    render(
      <Pagination>
        <PaginationContent>
          <PaginationItem>
            <PaginationLink href="#" size="sm" className="link-x">
              7
            </PaginationLink>
          </PaginationItem>
        </PaginationContent>
      </Pagination>,
    );

    const link = screen.getByRole("link", { name: "7" });
    expect(link).toHaveAttribute("data-size", "sm");
    expect(link).toHaveClass("link-x");
  });

  it("merges custom classes on the navigation, list and items", () => {
    render(
      <Pagination className="nav-x" data-testid="nav">
        <PaginationContent className="list-x" data-testid="list">
          <PaginationItem className="item-x" data-testid="item">
            <PaginationEllipsis className="ellipsis-x" data-testid="ellipsis" />
          </PaginationItem>
        </PaginationContent>
      </Pagination>,
    );

    expect(screen.getByTestId("nav")).toHaveClass("nav-x", "justify-center");
    expect(screen.getByTestId("list")).toHaveClass("list-x", "gap-0.5");
    expect(screen.getByTestId("item")).toHaveAttribute(
      "data-slot",
      "pagination-item",
    );
    expect(screen.getByTestId("ellipsis")).toHaveClass("ellipsis-x", "size-8");
  });

  it("forwards refs to the navigation, list, item and link", () => {
    const navRef = createRef<HTMLElement>();
    const listRef = createRef<HTMLUListElement>();
    const itemRef = createRef<HTMLLIElement>();
    const linkRef = createRef<HTMLAnchorElement>();

    render(
      <Pagination ref={navRef}>
        <PaginationContent ref={listRef}>
          <PaginationItem ref={itemRef}>
            <PaginationLink href="#" ref={linkRef}>
              1
            </PaginationLink>
          </PaginationItem>
        </PaginationContent>
      </Pagination>,
    );

    expect(navRef.current).toBe(screen.getByRole("navigation"));
    expect(listRef.current).toBe(screen.getByRole("list"));
    expect(itemRef.current).toBe(screen.getByRole("listitem"));
    expect(linkRef.current).toBe(screen.getByRole("link", { name: "1" }));
  });

  it("works with state that drives the active page", async () => {
    function Stateful() {
      const [page, setPage] = useState(1);
      return (
        <>
          <Pager page={page} onPageChange={setPage} />
          <p>Current: {page}</p>
        </>
      );
    }
    render(<Stateful />);

    await userEvent.click(
      screen.getByRole("link", { name: "Go to next page" }),
    );

    expect(screen.getByText("Current: 2")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "2" })).toHaveAttribute(
      "aria-current",
      "page",
    );
  });
});
