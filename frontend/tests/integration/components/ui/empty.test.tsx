import { createRef } from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";

describe("Empty", () => {
  it("renders a full empty state with its parts", () => {
    render(
      <Empty>
        <EmptyHeader>
          <EmptyMedia variant="icon">
            <svg aria-hidden="true" />
          </EmptyMedia>
          <EmptyTitle>No projects yet</EmptyTitle>
          <EmptyDescription>Create one to get started.</EmptyDescription>
        </EmptyHeader>
        <EmptyContent>
          <button type="button">New project</button>
        </EmptyContent>
      </Empty>,
    );

    expect(screen.getByText("No projects yet")).toHaveAttribute(
      "data-slot",
      "empty-title",
    );
    expect(screen.getByText("Create one to get started.")).toHaveAttribute(
      "data-slot",
      "empty-description",
    );
    expect(screen.getByText("New project").parentElement).toHaveAttribute(
      "data-slot",
      "empty-content",
    );
    expect(
      screen.getByText("No projects yet").closest("[data-slot=empty-header]"),
    ).toBeInTheDocument();
  });

  it("marks the root container and merges its class name", () => {
    const { container } = render(<Empty className="min-h-64">Nothing</Empty>);

    const root = container.querySelector('[data-slot="empty"]');
    expect(root).toHaveClass("border-dashed", "text-center", "min-h-64");
    expect(root).toHaveTextContent("Nothing");
  });

  it("merges custom class names on header, title, description and content", () => {
    render(
      <Empty>
        <EmptyHeader className="header-x" data-testid="header">
          <EmptyTitle className="title-x">T</EmptyTitle>
          <EmptyDescription className="desc-x">D</EmptyDescription>
        </EmptyHeader>
        <EmptyContent className="content-x" data-testid="content">
          C
        </EmptyContent>
      </Empty>,
    );

    expect(screen.getByTestId("header")).toHaveClass("header-x", "max-w-sm");
    expect(screen.getByText("T")).toHaveClass("title-x", "font-medium");
    expect(screen.getByText("D")).toHaveClass(
      "desc-x",
      "text-muted-foreground",
    );
    expect(screen.getByTestId("content")).toHaveClass("content-x", "w-full");
  });

  it("uses the default media variant when none is given", () => {
    render(
      <EmptyMedia data-testid="media">
        <svg aria-hidden="true" />
      </EmptyMedia>,
    );

    const media = screen.getByTestId("media");
    expect(media).toHaveAttribute("data-slot", "empty-icon");
    expect(media).toHaveAttribute("data-variant", "default");
    expect(media).toHaveClass("bg-transparent");
    expect(media).not.toHaveClass("bg-muted");
  });

  it("applies the icon media variant", () => {
    render(
      <EmptyMedia variant="icon" className="media-x" data-testid="media">
        <svg aria-hidden="true" />
      </EmptyMedia>,
    );

    const media = screen.getByTestId("media");
    expect(media).toHaveAttribute("data-variant", "icon");
    expect(media).toHaveClass("bg-muted", "size-8", "media-x");
  });

  it("forwards refs to each part", () => {
    const rootRef = createRef<HTMLDivElement>();
    const headerRef = createRef<HTMLDivElement>();
    const mediaRef = createRef<HTMLDivElement>();
    const titleRef = createRef<HTMLDivElement>();
    const descriptionRef = createRef<HTMLDivElement>();
    const contentRef = createRef<HTMLDivElement>();

    render(
      <Empty ref={rootRef}>
        <EmptyHeader ref={headerRef}>
          <EmptyMedia ref={mediaRef} variant="icon">
            <svg aria-hidden="true" />
          </EmptyMedia>
          <EmptyTitle ref={titleRef}>T</EmptyTitle>
          <EmptyDescription ref={descriptionRef}>D</EmptyDescription>
        </EmptyHeader>
        <EmptyContent ref={contentRef}>C</EmptyContent>
      </Empty>,
    );

    expect(rootRef.current).toHaveAttribute("data-slot", "empty");
    expect(headerRef.current).toHaveAttribute("data-slot", "empty-header");
    expect(mediaRef.current).toHaveAttribute("data-slot", "empty-icon");
    expect(titleRef.current).toHaveAttribute("data-slot", "empty-title");
    expect(descriptionRef.current).toHaveAttribute(
      "data-slot",
      "empty-description",
    );
    expect(contentRef.current).toHaveAttribute("data-slot", "empty-content");
  });
});
