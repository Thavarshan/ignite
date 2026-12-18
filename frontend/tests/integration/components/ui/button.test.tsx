import { createRef } from "react";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { Button, buttonVariants } from "@/components/ui/button";

describe("Button", () => {
  it("renders a native button with default variant and size", () => {
    render(<Button>Save</Button>);

    const button = screen.getByRole("button", { name: "Save" });
    expect(button.tagName).toBe("BUTTON");
    expect(button).toHaveAttribute("data-slot", "button");
    expect(button).toHaveAttribute("data-variant", "default");
    expect(button).toHaveAttribute("data-size", "default");
    expect(button).toHaveClass("bg-primary");
    expect(button).toHaveClass("h-8");
  });

  it.each([
    ["outline", "border-border"],
    ["secondary", "bg-secondary"],
    ["ghost", "hover:bg-muted"],
    ["destructive", "text-destructive"],
    ["link", "underline-offset-4"],
  ] as const)("applies the %s variant", (variant, expectedClass) => {
    render(<Button variant={variant}>Action</Button>);

    const button = screen.getByRole("button", { name: "Action" });
    expect(button).toHaveAttribute("data-variant", variant);
    expect(button.className).toContain(expectedClass);
  });

  it.each([
    ["xs", "h-6"],
    ["sm", "h-7"],
    ["lg", "h-9"],
    ["icon", "size-8"],
    ["icon-xs", "size-6"],
    ["icon-sm", "size-7"],
    ["icon-lg", "size-9"],
  ] as const)("applies the %s size", (size, expectedClass) => {
    render(<Button size={size}>Action</Button>);

    const button = screen.getByRole("button", { name: "Action" });
    expect(button).toHaveAttribute("data-size", size);
    expect(button).toHaveClass(expectedClass);
  });

  it("merges a custom className with the variant classes", () => {
    render(<Button className="custom-class w-full">Wide</Button>);

    const button = screen.getByRole("button", { name: "Wide" });
    expect(button).toHaveClass("custom-class", "w-full", "bg-primary");
  });

  it("passes native props through", async () => {
    const onClick = vi.fn();
    render(
      <Button type="submit" name="intent" value="save" onClick={onClick}>
        Save
      </Button>,
    );

    const button = screen.getByRole("button", { name: "Save" });
    expect(button).toHaveAttribute("type", "submit");
    expect(button).toHaveAttribute("name", "intent");
    expect(button).toHaveAttribute("value", "save");

    await userEvent.click(button);
    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it("does not fire click when disabled", async () => {
    const onClick = vi.fn();
    render(
      <Button disabled onClick={onClick}>
        Locked
      </Button>,
    );

    const button = screen.getByRole("button", { name: "Locked" });
    expect(button).toBeDisabled();

    await userEvent.click(button);
    expect(onClick).not.toHaveBeenCalled();
  });

  it("forwards the ref to the button element", () => {
    const ref = createRef<HTMLButtonElement>();
    render(<Button ref={ref}>Focus me</Button>);

    expect(ref.current).toBe(screen.getByRole("button", { name: "Focus me" }));
    ref.current?.focus();
    expect(ref.current).toHaveFocus();
  });

  it("renders its child element instead of a button when asChild is set", () => {
    render(
      <Button asChild variant="link" size="lg" className="extra">
        <a href="/docs">Read the docs</a>
      </Button>,
    );

    const link = screen.getByRole("link", { name: "Read the docs" });
    expect(link.tagName).toBe("A");
    expect(link).toHaveAttribute("href", "/docs");
    expect(link).toHaveAttribute("data-slot", "button");
    expect(link).toHaveAttribute("data-variant", "link");
    expect(link).toHaveAttribute("data-size", "lg");
    expect(link).toHaveClass("extra", "underline-offset-4", "h-9");
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  it("builds class names through buttonVariants", () => {
    expect(buttonVariants({ variant: "destructive", size: "icon" })).toContain(
      "bg-destructive/10",
    );
    expect(buttonVariants()).toContain("bg-primary");
  });
});
