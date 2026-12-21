import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import UserProfilePage from "@/pages/users/[username]";
import { apiUrl, errorBody } from "../../../support/api";
import { collection, makeUser } from "../../../support/fixtures";
import { server } from "../../../support/server";
import { signIn } from "../../../support/session";
import { renderPage } from "../helpers/render-page";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/users/[username]",
    asPath: "/users/grace",
    isReady: true,
    query: {},
    push: vi.fn(() => Promise.resolve(true)),
    replace: vi.fn(() => Promise.resolve(true)),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

const grace = makeUser({
  id: 2,
  name: "Grace Hopper",
  username: "grace",
  email: "grace@example.com",
});

// The API profile never includes the email address. The extra field checks
// that the page does not render one even if it were sent.
const profile = {
  name: grace.name,
  username: grace.username,
  created_at: grace.created_at,
  email: grace.email,
};

describe("user profile page", () => {
  beforeEach(() => {
    mocks.router.asPath = "/users/grace";
    mocks.router.query = { username: "grace" };
    mocks.router.replace.mockClear();
  });

  it("labels your own profile and lets you copy the username", async () => {
    server.use(
      ...signIn({ user: makeUser({ username: "grace" }) }),
      http.get(apiUrl("/v1/users/grace"), () => HttpResponse.json(profile)),
    );
    renderPage(<UserProfilePage />);

    await screen.findByRole("heading", { name: "Grace Hopper" });
    expect(await screen.findByText("You")).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: "Copy username" }),
    ).toBeInTheDocument();
  });

  it("does not label someone else's profile as yours", async () => {
    server.use(
      ...signIn({ user: makeUser({ username: "someone-else" }) }),
      http.get(apiUrl("/v1/users/grace"), () => HttpResponse.json(profile)),
    );
    renderPage(<UserProfilePage />);

    await screen.findByRole("heading", { name: "Grace Hopper" });
    expect(screen.queryByText("You")).not.toBeInTheDocument();
  });

  it("sends visitors to sign in and returns them to the profile", async () => {
    renderPage(<UserProfilePage />);

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith({
        pathname: "/login",
        query: { next: "/users/grace" },
      });
    });
  });

  it("shows the name, username, and join date without the email address", async () => {
    server.use(
      ...signIn(),
      http.get(apiUrl("/v1/users/grace"), () => HttpResponse.json(profile)),
    );
    const page = renderPage(<UserProfilePage />);

    expect(
      await screen.findByRole("heading", { name: "Grace Hopper" }),
    ).toBeVisible();
    expect(screen.getAllByText("@grace")).toHaveLength(2);
    expect(screen.getByText(/^Joined/)).toBeInTheDocument();
    expect(screen.getByText("GH")).toBeInTheDocument();
    expect(screen.queryByText("grace@example.com")).not.toBeInTheDocument();
    expect(
      within(screen.getByRole("navigation", { name: "breadcrumb" })).getByText(
        "Profile",
      ),
    ).toBeInTheDocument();
    await waitFor(() => {
      expect(page.title()).toBe("Grace Hopper · Ignite");
    });
  });

  it("requests the profile for the username in the address", async () => {
    mocks.router.query = { username: "grace-h" };
    const requested = vi.fn();
    server.use(
      ...signIn(),
      http.get(apiUrl("/v1/users/grace-h"), () => {
        requested();
        return HttpResponse.json({ ...profile, username: "grace-h" });
      }),
    );
    renderPage(<UserProfilePage />);

    expect((await screen.findAllByText("@grace-h")).length).toBeGreaterThan(0);
    expect(requested).toHaveBeenCalledTimes(1);
  });

  it("shows the profile title while the profile is loading", async () => {
    server.use(
      ...signIn(),
      http.get(apiUrl("/v1/users/grace"), () => HttpResponse.json(profile)),
    );
    const page = renderPage(<UserProfilePage />);

    await waitFor(() => {
      expect(page.title()).toBe("Profile · Ignite");
    });
    expect(
      await screen.findByRole("heading", { name: "Grace Hopper" }),
    ).toBeVisible();
  });

  it("shows the error and loads the profile again on retry", async () => {
    let attempts = 0;
    server.use(
      ...signIn(),
      http.get(apiUrl("/v1/users/grace"), () => {
        attempts += 1;
        if (attempts === 1) {
          return HttpResponse.json(
            errorBody("not_found", "No user has that username."),
            { status: 404 },
          );
        }
        return HttpResponse.json(profile);
      }),
    );
    renderPage(<UserProfilePage />);

    expect(
      await screen.findByText("No user has that username."),
    ).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));

    expect(
      await screen.findByRole("heading", { name: "Grace Hopper" }),
    ).toBeVisible();
    expect(attempts).toBe(2);
  });

  it("does not request a profile when no username is given", async () => {
    mocks.router.query = {};
    const requested = vi.fn();
    server.use(
      ...signIn(),
      http.all(apiUrl("/v1/*"), () => {
        requested();
        return HttpResponse.json(collection([]));
      }),
    );
    renderPage(<UserProfilePage />);

    expect(
      await screen.findByRole("heading", { name: "Profile" }),
    ).toBeVisible();
    expect(requested).not.toHaveBeenCalled();
  });
});
