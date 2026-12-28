import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import DashboardPage from "@/pages/dashboard";
import { apiUrl, errorBody, getJson } from "../../support/api";
import {
  collection,
  makeChannel,
  makePermission,
  makeUser,
} from "../../support/fixtures";
import { server } from "../../support/server";
import {
  signIn as signInSession,
  signInAsAdmin,
} from "../../support/session";
import { gate, readBody, renderPage } from "./helpers/render-page";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/dashboard",
    asPath: "/dashboard",
    isReady: true,
    query: {},
    push: vi.fn(() => Promise.resolve(true)),
    replace: vi.fn(() => Promise.resolve(true)),
  },
}));

vi.mock("@/lib/router", () => ({ useRouter: () => mocks.router }));

function signIn(options: Parameters<typeof signInSession>[0] = {}) {
  return signInSession({
    ...options,
    permissions: [
      makePermission({ name: "channels:read" }),
      ...(options.permissions ?? []),
    ],
  });
}

const general = makeChannel({
  id: 1,
  name: "General",
  slug: "general",
  description: "Everything else.",
});
const support = makeChannel({
  id: 2,
  name: "Support",
  slug: "support",
  description: "Help desk for customers.",
});

describe("dashboard page", () => {
  beforeEach(() => {
    mocks.router.asPath = "/dashboard";
    mocks.router.replace.mockClear();
  });

  it("sends visitors to sign in and keeps the page as the next destination", async () => {
    mocks.router.asPath = "/dashboard";
    renderPage(<DashboardPage />);

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith({
        pathname: "/login",
        query: { next: "/dashboard" },
      });
    });
  });

  it("sends visitors to plain sign in when the path is not safe to return to", async () => {
    mocks.router.asPath = "//evil.example";
    renderPage(<DashboardPage />);

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/login");
    });
  });

  it("does not request channels without read permission", async () => {
    const requested = vi.fn();
    server.use(
      ...signInSession({
        permissions: [makePermission({ name: "channels:create" })],
      }),
      http.get(apiUrl("/v1/channels"), () => {
        requested();
        return HttpResponse.json(collection([general]));
      }),
    );
    renderPage(<DashboardPage />);

    expect(
      await screen.findByText("You do not have access to this page"),
    ).toBeVisible();
    expect(
      await screen.findByRole("button", { name: "New channel" }),
    ).toBeVisible();
    expect(requested).not.toHaveBeenCalled();
  });

  it("greets the signed-in user by first name and lists channels", async () => {
    server.use(
      ...signIn({ user: makeUser({ name: "Grace Hopper" }) }),
      getJson("/v1/channels", collection([general, support])),
    );
    const page = renderPage(<DashboardPage />);

    expect(
      await screen.findByRole("heading", {
        name: /Good (morning|afternoon|evening), Grace$/,
      }),
    ).toBeVisible();
    expect(await screen.findByText("General")).toBeInTheDocument();
    expect(screen.getByText("Support")).toBeInTheDocument();
    expect(screen.getByText("Everything else.")).toBeInTheDocument();
    expect(screen.queryByText("2 of 2 channels")).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: /General/ })).toHaveAttribute(
      "href",
      "/channels/general",
    );
    expect(mocks.router.replace).not.toHaveBeenCalled();
    await waitFor(() => {
      expect(page.title()).toBe("Channels · Ignite");
    });
  });

  it("summarises the channels at a glance", async () => {
    const fresh = makeChannel({
      id: 3,
      name: "Fresh",
      slug: "fresh",
      updated_at: new Date().toISOString(),
    });
    const stale = makeChannel({
      id: 4,
      name: "Stale",
      slug: "stale",
      updated_at: "2020-01-01T00:00:00Z",
    });
    server.use(
      ...signIn(),
      getJson("/v1/channels", collection([stale, fresh])),
    );
    renderPage(<DashboardPage />);

    await screen.findByText("Fresh");
    expect(
      screen.getByText("Channels", { selector: "p" }).previousSibling,
    ).toHaveTextContent("2");
    expect(
      screen.getByText("Active in the last day").previousSibling,
    ).toHaveTextContent("1");
    expect(screen.getByText("In Fresh")).toBeInTheDocument();
  });

  it("hides the summary when channels fail to load", async () => {
    server.use(
      ...signIn(),
      http.get(apiUrl("/v1/channels"), () =>
        HttpResponse.json(errorBody("server_error", "Down."), { status: 500 }),
      ),
    );
    renderPage(<DashboardPage />);

    await screen.findByRole("button", { name: "Try again" });
    expect(
      screen.queryByText("Active in the last day"),
    ).not.toBeInTheDocument();
  });

  it("filters channels by name or description as the user types", async () => {
    server.use(
      ...signIn(),
      getJson("/v1/channels", collection([general, support])),
    );
    renderPage(<DashboardPage />);
    await screen.findByText("General");

    await userEvent.type(
      screen.getByRole("textbox", { name: "Search channels" }),
      "help",
    );

    expect(screen.getByText("Support")).toBeInTheDocument();
    expect(screen.queryByText("General")).not.toBeInTheDocument();
    expect(screen.getByText("1 of 2 channels")).toHaveAttribute(
      "aria-live",
      "polite",
    );

    await userEvent.click(
      screen.getByRole("button", { name: "Clear search field" }),
    );
    expect(screen.getByText("General")).toBeInTheDocument();
    expect(screen.queryByText("2 of 2 channels")).not.toBeInTheDocument();
  });

  it("searches channels that have no description without matching them by accident", async () => {
    const bare = makeChannel({
      id: 4,
      name: "Random",
      slug: "random",
      description: null,
    });
    server.use(
      ...signIn(),
      getJson("/v1/channels", collection([bare, support])),
    );
    renderPage(<DashboardPage />);
    await screen.findByText("Random");

    await userEvent.type(
      screen.getByRole("textbox", { name: "Search channels" }),
      "help",
    );

    expect(screen.getByText("Support")).toBeInTheDocument();
    expect(screen.queryByText("Random")).not.toBeInTheDocument();
  });

  it("says when no channel matches the search", async () => {
    server.use(
      ...signIn(),
      getJson("/v1/channels", collection([general, support])),
    );
    renderPage(<DashboardPage />);
    await screen.findByText("General");

    await userEvent.type(
      screen.getByRole("textbox", { name: "Search channels" }),
      "zzz",
    );

    expect(
      screen.getByText("No channels match “zzz”"),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Try a different search, or clear it to see all channels."),
    ).toBeInTheDocument();
    expect(screen.getByText("0 of 2 channels")).toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Clear search" }));
    expect(screen.getByText("General")).toBeInTheDocument();
    expect(screen.getByText("Support")).toBeInTheDocument();
  });

  it("explains an empty workspace to a member", async () => {
    const hold = gate();
    const requested = vi.fn();
    server.use(
      ...signIn(),
      http.get(apiUrl("/v1/channels"), async () => {
        requested();
        await hold.promise;
        return HttpResponse.json(collection([]));
      }),
    );
    renderPage(<DashboardPage />);
    await waitFor(() => {
      expect(requested).toHaveBeenCalledTimes(1);
    });

    hold.release();
    expect(await screen.findByText("No channels yet")).toBeInTheDocument();
    expect(
      screen.getByText("No channels have been created yet."),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: /New channel/ }),
    ).not.toBeInTheDocument();
  });

  it("shows a retry button when channels fail to load and loads them on retry", async () => {
    let attempts = 0;
    server.use(
      ...signIn(),
      http.get(apiUrl("/v1/channels"), () => {
        attempts += 1;
        if (attempts === 1) {
          return HttpResponse.json(
            errorBody("server_error", "The channel service is down."),
            { status: 500 },
          );
        }
        return HttpResponse.json(collection([general]));
      }),
    );
    renderPage(<DashboardPage />);

    expect(
      await screen.findByText("The channel service is down."),
    ).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));

    expect(await screen.findByText("General")).toBeInTheDocument();
    expect(attempts).toBe(2);
  });

  it("does not offer channel creation to members", async () => {
    server.use(...signIn(), getJson("/v1/channels", collection([general])));
    renderPage(<DashboardPage />);
    await screen.findByText("General");

    expect(
      screen.queryByRole("button", { name: /New channel/ }),
    ).not.toBeInTheDocument();
  });

  it("lets an administrator create a channel and shows it in the list", async () => {
    let channels = [general];
    const bodies: unknown[] = [];
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/channels"), () =>
        HttpResponse.json(collection(channels)),
      ),
      http.post(apiUrl("/v1/channels"), async ({ request }) => {
        bodies.push(await readBody(request));
        const created = makeChannel({
          id: 3,
          name: "Announcements",
          slug: "announcements",
          description: "News only.",
        });
        channels = [...channels, created];
        return HttpResponse.json(created, { status: 201 });
      }),
    );
    renderPage(<DashboardPage />);
    await screen.findByText("General");

    await userEvent.click(screen.getByRole("button", { name: /New channel/ }));
    await userEvent.type(
      await screen.findByLabelText("Name"),
      "  Announcements ",
    );
    await userEvent.type(screen.getByLabelText("Description"), "News only.");
    await userEvent.click(
      screen.getByRole("button", { name: "Create channel" }),
    );

    expect(await screen.findByText("Announcements")).toBeInTheDocument();
    expect(bodies).toEqual([
      { name: "Announcements", description: "News only." },
    ]);
    expect(await screen.findByText("Channel created")).toBeInTheDocument();
  });

  it("invites an administrator to create the first channel", async () => {
    const hold = gate();
    const requested = vi.fn();
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/channels"), async () => {
        requested();
        await hold.promise;
        return HttpResponse.json(collection([]));
      }),
    );
    renderPage(<DashboardPage />);
    await waitFor(() => {
      expect(requested).toHaveBeenCalledTimes(1);
    });
    hold.release();

    await userEvent.click(
      await screen.findByRole("button", { name: "Create channel" }),
    );
    expect(await screen.findByLabelText("Name")).toBeVisible();
    expect(
      screen.queryByRole("button", { name: "New channel" }),
    ).not.toBeInTheDocument();
  });

  it("signs the user out from the account menu and sends them to sign in", async () => {
    const logouts = vi.fn();
    server.use(
      ...signIn(),
      getJson("/v1/channels", collection([general])),
      http.post(apiUrl("/v1/logout"), () => {
        logouts();
        return new HttpResponse(null, { status: 204 });
      }),
    );
    renderPage(<DashboardPage />);
    await screen.findByText("General");

    await userEvent.click(screen.getByRole("button", { name: "Account menu" }));
    await userEvent.click(
      await screen.findByRole("menuitem", { name: /Sign out/ }),
    );

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/login");
    });
    expect(logouts).toHaveBeenCalledTimes(1);
    expect(window.localStorage.getItem("ignite.token")).toBeNull();
  });
});
