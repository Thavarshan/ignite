import { createRef } from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import {
  Avatar,
  AvatarBadge,
  AvatarFallback,
  AvatarGroup,
  AvatarGroupCount,
  AvatarImage,
} from "@/components/ui/avatar";

class FakeImage extends EventTarget {
  static instances: FakeImage[] = [];
  complete = false;
  naturalWidth = 0;
  src = "";

  constructor() {
    super();
    FakeImage.instances.push(this);
  }

  settle(outcome: "loaded" | "failed") {
    this.complete = true;
    this.naturalWidth = outcome === "loaded" ? 64 : 0;
    this.dispatchEvent(new Event(outcome === "loaded" ? "load" : "error"));
  }
}

function latestImage() {
  const image = FakeImage.instances.at(-1);
  if (!image) {
    throw new Error("no image was requested");
  }
  return image;
}

describe("Avatar", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    FakeImage.instances = [];
  });

  it("renders the fallback when the image has not loaded", () => {
    vi.stubGlobal("Image", FakeImage);

    render(
      <Avatar>
        <AvatarImage src="/ada.png" alt="Ada" />
        <AvatarFallback>AL</AvatarFallback>
      </Avatar>,
    );

    expect(screen.getByText("AL")).toHaveAttribute(
      "data-slot",
      "avatar-fallback",
    );
    expect(screen.queryByRole("img", { name: "Ada" })).not.toBeInTheDocument();
    expect(latestImage().complete).toBe(false);
  });

  it("shows the image and hides the fallback once it loads", async () => {
    vi.stubGlobal("Image", FakeImage);

    const { container } = render(
      <Avatar>
        <AvatarImage src="/ada.png" alt="Ada Lovelace" />
        <AvatarFallback>AL</AvatarFallback>
      </Avatar>,
    );

    latestImage().settle("loaded");

    const image = await screen.findByRole("img", { name: "Ada Lovelace" });
    expect(image).toHaveAttribute("data-slot", "avatar-image");
    expect(image).toHaveAttribute("src", "/ada.png");
    expect(image).toHaveClass("aspect-square", "size-full", "rounded-full");
    expect(screen.queryByText("AL")).not.toBeInTheDocument();
    expect(container.querySelector('[data-slot="avatar"]')).toBeInTheDocument();
  });

  it("keeps the fallback when the image fails to load", async () => {
    vi.stubGlobal("Image", FakeImage);

    render(
      <Avatar>
        <AvatarImage src="/broken.png" alt="Broken" />
        <AvatarFallback>?</AvatarFallback>
      </Avatar>,
    );

    latestImage().settle("failed");

    await waitFor(() => {
      expect(latestImage().complete).toBe(true);
    });
    expect(screen.getByText("?")).toBeInTheDocument();
    expect(
      screen.queryByRole("img", { name: "Broken" }),
    ).not.toBeInTheDocument();
  });

  it("delays the fallback when delayMs is set", async () => {
    vi.stubGlobal("Image", FakeImage);

    render(
      <Avatar>
        <AvatarImage src="/slow.png" alt="Slow" />
        <AvatarFallback delayMs={50}>SL</AvatarFallback>
      </Avatar>,
    );

    expect(screen.queryByText("SL")).not.toBeInTheDocument();
    expect(await screen.findByText("SL")).toBeInTheDocument();
  });

  it("renders the default size and the sm and lg sizes", () => {
    const { rerender } = render(
      <Avatar data-testid="avatar">
        <AvatarFallback>A</AvatarFallback>
      </Avatar>,
    );

    const avatar = screen.getByTestId("avatar");
    expect(avatar).toHaveAttribute("data-slot", "avatar");
    expect(avatar).toHaveAttribute("data-size", "default");
    expect(avatar).toHaveClass("size-8", "rounded-full");

    rerender(
      <Avatar data-testid="avatar" size="sm">
        <AvatarFallback>A</AvatarFallback>
      </Avatar>,
    );
    expect(avatar).toHaveAttribute("data-size", "sm");
    expect(avatar).toHaveClass("data-[size=sm]:size-6");

    rerender(
      <Avatar data-testid="avatar" size="lg">
        <AvatarFallback>A</AvatarFallback>
      </Avatar>,
    );
    expect(avatar).toHaveAttribute("data-size", "lg");
  });

  it("styles the fallback to match the avatar size", () => {
    render(
      <Avatar size="sm">
        <AvatarFallback className="fallback-x">AB</AvatarFallback>
      </Avatar>,
    );

    const fallback = screen.getByText("AB");
    expect(fallback).toHaveClass("fallback-x", "bg-muted", "rounded-full");
    expect(fallback).toHaveClass("group-data-[size=sm]/avatar:text-xs");
  });

  it("merges a custom className on the root", () => {
    render(
      <Avatar className="root-x" data-testid="avatar">
        <AvatarFallback>A</AvatarFallback>
      </Avatar>,
    );

    expect(screen.getByTestId("avatar")).toHaveClass("root-x", "rounded-full");
  });

  it("renders a badge positioned on the corner of the avatar", () => {
    render(
      <Avatar size="lg">
        <AvatarFallback>A</AvatarFallback>
        <AvatarBadge className="badge-x" aria-label="online" />
      </Avatar>,
    );

    const badge = screen.getByLabelText("online");
    expect(badge.tagName).toBe("SPAN");
    expect(badge).toHaveAttribute("data-slot", "avatar-badge");
    expect(badge).toHaveClass("badge-x", "absolute", "rounded-full");
  });

  it("groups avatars with a count indicator", () => {
    render(
      <AvatarGroup className="group-x" data-testid="group">
        <Avatar>
          <AvatarFallback>A</AvatarFallback>
        </Avatar>
        <Avatar>
          <AvatarFallback>B</AvatarFallback>
        </Avatar>
        <AvatarGroupCount className="count-x" data-testid="count">
          +3
        </AvatarGroupCount>
      </AvatarGroup>,
    );

    const group = screen.getByTestId("group");
    expect(group).toHaveAttribute("data-slot", "avatar-group");
    expect(group).toHaveClass("group-x", "-space-x-2");
    expect(group.querySelectorAll('[data-slot="avatar"]')).toHaveLength(2);

    const count = screen.getByTestId("count");
    expect(count).toHaveAttribute("data-slot", "avatar-group-count");
    expect(count).toHaveClass("count-x", "rounded-full");
    expect(count).toHaveTextContent("+3");
  });

  it("forwards refs to the avatar, image, fallback, badge, group and count", async () => {
    vi.stubGlobal("Image", FakeImage);
    const avatarRef = createRef<HTMLSpanElement>();
    const fallbackRef = createRef<HTMLSpanElement>();
    const badgeRef = createRef<HTMLSpanElement>();
    const groupRef = createRef<HTMLDivElement>();
    const countRef = createRef<HTMLDivElement>();
    const imageRef = createRef<HTMLImageElement>();

    render(
      <AvatarGroup ref={groupRef}>
        <Avatar ref={avatarRef}>
          <AvatarImage ref={imageRef} src="/ref.png" alt="Ref" />
          <AvatarFallback ref={fallbackRef}>R</AvatarFallback>
          <AvatarBadge ref={badgeRef} />
        </Avatar>
        <AvatarGroupCount ref={countRef}>+1</AvatarGroupCount>
      </AvatarGroup>,
    );

    expect(avatarRef.current).toHaveAttribute("data-slot", "avatar");
    expect(fallbackRef.current).toHaveAttribute("data-slot", "avatar-fallback");
    expect(badgeRef.current).toHaveAttribute("data-slot", "avatar-badge");
    expect(groupRef.current).toHaveAttribute("data-slot", "avatar-group");
    expect(countRef.current).toHaveAttribute("data-slot", "avatar-group-count");

    latestImage().settle("loaded");

    await waitFor(() => {
      expect(imageRef.current).toBe(screen.getByRole("img", { name: "Ref" }));
    });
  });
});
