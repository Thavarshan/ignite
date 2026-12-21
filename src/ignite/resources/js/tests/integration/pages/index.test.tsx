import { screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import HomePage from "@/pages/index";
import { signIn } from "../../support/session";
import { server } from "../../support/server";
import { renderPage } from "./helpers/render-page";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/",
    asPath: "/",
    isReady: true,
    query: {},
    push: vi.fn(() => Promise.resolve(true)),
    replace: vi.fn(() => Promise.resolve(true)),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

describe("home page", () => {
  beforeEach(() => {
    mocks.router.replace.mockClear();
  });

  it("introduces Ignite to visitors and offers sign in and sign up", async () => {
    const page = renderPage(<HomePage />);

    expect(
      await screen.findByRole("heading", {
        name: "Discuss, automate and govern in one place.",
      }),
    ).toBeVisible();
    expect(screen.getByText("Channels and threads")).toBeInTheDocument();
    expect(screen.getByText("AI workflows")).toBeInTheDocument();
    expect(screen.getByText("Roles and permissions")).toBeInTheDocument();
    expect(screen.getByText("Notifications")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Get started" })).toHaveAttribute(
      "href",
      "/register",
    );
    expect(screen.getAllByRole("link", { name: "Sign in" })).toHaveLength(2);
    expect(mocks.router.replace).not.toHaveBeenCalled();
    await waitFor(() => {
      expect(page.title()).toBe("Ignite");
    });
  });

  it("sends signed-in users to the dashboard instead of the landing content", async () => {
    server.use(...signIn());
    renderPage(<HomePage />);

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/dashboard");
    });
    expect(
      screen.queryByRole("heading", {
        name: "Discuss, automate and govern in one place.",
      }),
    ).not.toBeInTheDocument();
  });

  it("shows a loader while the session is being restored", async () => {
    server.use(...signIn());
    renderPage(<HomePage />);

    expect(screen.getByRole("status")).toHaveTextContent("Loading...");
    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/dashboard");
    });
  });
});
