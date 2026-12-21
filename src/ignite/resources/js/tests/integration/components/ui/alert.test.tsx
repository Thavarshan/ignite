import { createRef } from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import {
  Alert,
  AlertAction,
  AlertDescription,
  AlertTitle,
} from "@/components/ui/alert";

describe("Alert", () => {
  it("renders an alert region with title and description", () => {
    render(
      <Alert>
        <AlertTitle>Heads up</AlertTitle>
        <AlertDescription>Your trial ends soon.</AlertDescription>
      </Alert>,
    );

    const alert = screen.getByRole("alert");
    expect(alert).toHaveAttribute("data-slot", "alert");
    expect(alert).toHaveClass("bg-card", "text-card-foreground");
    expect(screen.getByText("Heads up")).toHaveAttribute(
      "data-slot",
      "alert-title",
    );
    expect(screen.getByText("Your trial ends soon.")).toHaveAttribute(
      "data-slot",
      "alert-description",
    );
  });

  it("applies the destructive variant", () => {
    render(
      <Alert variant="destructive" data-testid="alert">
        <AlertDescription>Payment failed</AlertDescription>
      </Alert>,
    );

    const alert = screen.getByTestId("alert");
    expect(alert).toHaveClass("text-destructive");
    expect(alert).not.toHaveClass("text-card-foreground");
  });

  it("renders an action slot in the corner", () => {
    render(
      <Alert>
        <AlertTitle>Update</AlertTitle>
        <AlertAction>
          <button type="button">Dismiss</button>
        </AlertAction>
      </Alert>,
    );

    const action = screen.getByRole("button", {
      name: "Dismiss",
    }).parentElement;
    expect(action).toHaveAttribute("data-slot", "alert-action");
    expect(action).toHaveClass("absolute", "top-2", "right-2");
  });

  it("merges custom class names on every part", () => {
    render(
      <Alert data-testid="alert" className="alert-x">
        <AlertTitle data-testid="title" className="title-x">
          T
        </AlertTitle>
        <AlertDescription data-testid="description" className="desc-x">
          D
        </AlertDescription>
        <AlertAction data-testid="action" className="action-x">
          A
        </AlertAction>
      </Alert>,
    );

    expect(screen.getByTestId("alert")).toHaveClass("alert-x", "rounded-lg");
    expect(screen.getByTestId("title")).toHaveClass("title-x", "font-medium");
    expect(screen.getByTestId("description")).toHaveClass("desc-x");
    expect(screen.getByTestId("action")).toHaveClass("action-x");
  });

  it("forwards refs to the alert, title, description and action elements", () => {
    const alertRef = createRef<HTMLDivElement>();
    const titleRef = createRef<HTMLDivElement>();
    const descriptionRef = createRef<HTMLDivElement>();
    const actionRef = createRef<HTMLDivElement>();

    render(
      <Alert ref={alertRef}>
        <AlertTitle ref={titleRef}>T</AlertTitle>
        <AlertDescription ref={descriptionRef}>D</AlertDescription>
        <AlertAction ref={actionRef}>A</AlertAction>
      </Alert>,
    );

    expect(alertRef.current).toBe(screen.getByRole("alert"));
    expect(titleRef.current).toHaveTextContent("T");
    expect(descriptionRef.current).toHaveTextContent("D");
    expect(actionRef.current).toHaveTextContent("A");
  });
});
