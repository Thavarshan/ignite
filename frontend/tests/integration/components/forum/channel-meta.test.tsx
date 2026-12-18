import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ChannelMeta } from "@/components/forum/channel-meta";
import { makeChannel, makeThread } from "../../../support/fixtures";

describe("ChannelMeta", () => {
  it("shows when the channel was created and last active, and a copy button", () => {
    render(<ChannelMeta channel={makeChannel()} threads={undefined} />);

    expect(screen.getByText(/^Created/)).toBeInTheDocument();
    expect(screen.getByText(/^Active/)).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Copy channel link" }),
    ).toBeInTheDocument();
    expect(screen.queryByText(/on this page/)).not.toBeInTheDocument();
  });

  it("counts the threads on the page, with the right plural", () => {
    const { rerender } = render(
      <ChannelMeta channel={makeChannel()} threads={[makeThread()]} />,
    );
    expect(screen.getByText(/1 thread on/)).toBeInTheDocument();

    rerender(
      <ChannelMeta
        channel={makeChannel()}
        threads={[makeThread({ id: 1 }), makeThread({ id: 2 })]}
      />,
    );
    expect(screen.getByText(/2 threads on/)).toBeInTheDocument();
  });
});
