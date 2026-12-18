import { createRef } from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

describe("Card", () => {
  it("renders a full card with its sections", () => {
    const { container } = render(
      <Card>
        <CardHeader>
          <CardTitle>Plan</CardTitle>
          <CardDescription>Monthly billing</CardDescription>
          <CardAction>
            <button type="button">Edit</button>
          </CardAction>
        </CardHeader>
        <CardContent>Unlimited seats</CardContent>
        <CardFooter>
          <button type="button">Upgrade</button>
        </CardFooter>
      </Card>,
    );

    expect(screen.getByText("Plan")).toHaveAttribute("data-slot", "card-title");
    expect(screen.getByText("Monthly billing")).toHaveAttribute(
      "data-slot",
      "card-description",
    );
    expect(screen.getByText("Edit").parentElement).toHaveAttribute(
      "data-slot",
      "card-action",
    );
    expect(screen.getByText("Unlimited seats")).toHaveAttribute(
      "data-slot",
      "card-content",
    );
    expect(screen.getByText("Upgrade").parentElement).toHaveAttribute(
      "data-slot",
      "card-footer",
    );
    expect(container.querySelector('[data-slot="card-header"]')).toBeTruthy();
  });

  it("defaults to the default size and supports the sm size", () => {
    const { rerender } = render(<Card data-testid="card">Body</Card>);

    const card = screen.getByTestId("card");
    expect(card).toHaveAttribute("data-slot", "card");
    expect(card).toHaveAttribute("data-size", "default");

    rerender(
      <Card data-testid="card" size="sm">
        Body
      </Card>,
    );
    expect(card).toHaveAttribute("data-size", "sm");
  });

  it("merges custom class names on every part", () => {
    render(
      <Card data-testid="card" className="card-x">
        <CardHeader data-testid="header" className="header-x">
          <CardTitle data-testid="title" className="title-x">
            T
          </CardTitle>
          <CardDescription data-testid="description" className="desc-x">
            D
          </CardDescription>
          <CardAction data-testid="action" className="action-x">
            A
          </CardAction>
        </CardHeader>
        <CardContent data-testid="content" className="content-x">
          C
        </CardContent>
        <CardFooter data-testid="footer" className="footer-x">
          F
        </CardFooter>
      </Card>,
    );

    expect(screen.getByTestId("card")).toHaveClass("card-x", "ring-1");
    expect(screen.getByTestId("header")).toHaveClass("header-x", "grid");
    expect(screen.getByTestId("title")).toHaveClass("title-x", "font-medium");
    expect(screen.getByTestId("description")).toHaveClass(
      "desc-x",
      "text-muted-foreground",
    );
    expect(screen.getByTestId("action")).toHaveClass("action-x", "col-start-2");
    expect(screen.getByTestId("content")).toHaveClass("content-x");
    expect(screen.getByTestId("footer")).toHaveClass("footer-x", "border-t");
  });

  it("forwards refs to the underlying div elements", () => {
    const cardRef = createRef<HTMLDivElement>();
    const headerRef = createRef<HTMLDivElement>();
    const titleRef = createRef<HTMLDivElement>();
    const descriptionRef = createRef<HTMLDivElement>();
    const actionRef = createRef<HTMLDivElement>();
    const contentRef = createRef<HTMLDivElement>();
    const footerRef = createRef<HTMLDivElement>();

    render(
      <Card ref={cardRef}>
        <CardHeader ref={headerRef}>
          <CardTitle ref={titleRef}>T</CardTitle>
          <CardDescription ref={descriptionRef}>D</CardDescription>
          <CardAction ref={actionRef}>A</CardAction>
        </CardHeader>
        <CardContent ref={contentRef}>C</CardContent>
        <CardFooter ref={footerRef}>F</CardFooter>
      </Card>,
    );

    expect(cardRef.current).toHaveAttribute("data-slot", "card");
    expect(headerRef.current).toHaveAttribute("data-slot", "card-header");
    expect(titleRef.current).toHaveAttribute("data-slot", "card-title");
    expect(descriptionRef.current).toHaveAttribute(
      "data-slot",
      "card-description",
    );
    expect(actionRef.current).toHaveAttribute("data-slot", "card-action");
    expect(contentRef.current).toHaveAttribute("data-slot", "card-content");
    expect(footerRef.current).toHaveAttribute("data-slot", "card-footer");
  });
});
