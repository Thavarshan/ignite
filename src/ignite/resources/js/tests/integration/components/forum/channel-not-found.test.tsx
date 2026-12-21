import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AuthProvider } from "@/contexts/auth-context";
import { ChannelNotFound } from "@/components/forum/channel-not-found";
import { makeUser } from "../../../support/fixtures";
import { signIn } from "../../../support/session";
import { server } from "../../../support/server";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/channels/missing",
    asPath: "/channels/missing",
    isReady: true,
    query: {},
    push: vi.fn(() => Promise.resolve(true)),
    replace: vi.fn(() => Promise.resolve(true)),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

describe("ChannelNotFound", () => {
  it("explains that the channel could not be found and links back to the channels", async () => {
    server.use(...signIn({ user: makeUser() }));
    render(
      <AuthProvider>
        <ChannelNotFound />
      </AuthProvider>,
    );

    expect(
      await screen.findByText("We could not find that channel"),
    ).toBeInTheDocument();
    expect(
      screen.getByText("It may have been renamed or removed.", {
        exact: false,
      }),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Browse all channels" }),
    ).toHaveAttribute("href", "/dashboard");
  });
});
