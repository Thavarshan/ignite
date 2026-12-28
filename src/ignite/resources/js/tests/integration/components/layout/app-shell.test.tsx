import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AppShell } from "@/components/layout/app-shell";
import { AuthProvider } from "@/contexts/auth-context";
import { apiUrl, getJson, jsonHandler } from "../../../support/api";
import {
  collection,
  makeChannel,
  makePermission,
  makeUser,
} from "../../../support/fixtures";
import { server } from "../../../support/server";
import { signIn, signInAsAdmin } from "../../../support/session";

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

beforeEach(() => {
  vi.clearAllMocks();
  mocks.router.pathname = "/dashboard";
  mocks.router.asPath = "/dashboard";
});

type ShellProps = Partial<Parameters<typeof AppShell>[0]>;

function renderShell(props: ShellProps = {}) {
  return render(
    <AuthProvider>
      <AppShell title="Channels" {...props}>
        <p>Page content</p>
      </AppShell>
    </AuthProvider>,
  );
}

function openAccountMenu() {
  return userEvent.click(screen.getByRole("button", { name: "Account menu" }));
}

describe("AppShell", () => {
  it("shows the title, the body and the footer", async () => {
    server.use(
      ...signIn({
        permissions: [
          makePermission({ name: "channels:read" }),
          makePermission({ name: "workflows:read" }),
        ],
      }),
    );
    renderShell({ title: "Channels" });

    expect(
      screen.getByRole("heading", { level: 1, name: "Channels" }),
    ).toBeInTheDocument();
    expect(screen.getByText("Page content")).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Skip to main content" }),
    ).toHaveAttribute("href", "#main-content");
    expect(screen.getByRole("main")).toHaveAttribute("tabindex", "-1");
    await screen.findByText("AL");

    const primaryNavigation = screen.getByRole("navigation", {
      name: "Primary navigation",
    });
    expect(
      await within(primaryNavigation).findByRole("link", { name: "Channels" }),
    ).toHaveAttribute("aria-current", "page");

    const footer = screen.getByRole("contentinfo");
    expect(
      within(footer).getByRole("link", {
        name: "Find your team in channels",
      }),
    ).toHaveAttribute("href", "/dashboard");
    expect(
      within(footer).getByRole("navigation", { name: "Workspace footer" }),
    ).toBeInTheDocument();
    await userEvent.click(
      within(footer).getByRole("button", { name: /Keyboard shortcuts/ }),
    );
    expect(
      await screen.findByRole("heading", { name: "Keyboard shortcuts" }),
    ).toBeInTheDocument();
  });

  it("marks the exact current destination in primary navigation", async () => {
    server.use(
      ...signIn({
        permissions: [
          makePermission({ name: "channels:read" }),
          makePermission({ name: "workflows:read" }),
        ],
      }),
    );
    mocks.router.pathname = "/workflows";
    mocks.router.asPath = "/workflows";
    renderShell();

    const primaryNavigation = screen.getByRole("navigation", {
      name: "Primary navigation",
    });
    expect(
      await within(primaryNavigation).findByRole("link", {
        name: "AI workflows",
      }),
    ).toHaveAttribute("aria-current", "page");
    expect(
      await within(primaryNavigation).findByRole("link", { name: "Channels" }),
    ).not.toHaveAttribute("aria-current");
    await screen.findByText("AL");
  });

  it("shows the description only when one is given", async () => {
    server.use(...signIn());
    const { rerender } = renderShell();

    expect(
      screen.queryByText("Talk to other members."),
    ).not.toBeInTheDocument();

    rerender(
      <AuthProvider>
        <AppShell title="Channels" description="Talk to other members.">
          <p>Page content</p>
        </AppShell>
      </AuthProvider>,
    );

    expect(screen.getByText("Talk to other members.")).toBeInTheDocument();
    await screen.findByText("AL");
  });

  it("renders the actions beside the title when given", async () => {
    server.use(...signIn());
    renderShell({ actions: <button type="button">New channel</button> });

    expect(
      screen.getByRole("button", { name: "New channel" }),
    ).toBeInTheDocument();
    await screen.findByText("AL");
  });

  it("does not render a breadcrumb trail without crumbs", async () => {
    server.use(...signIn());
    renderShell({ breadcrumbs: [] });

    expect(
      screen.queryByRole("navigation", { name: "breadcrumb" }),
    ).not.toBeInTheDocument();
    await screen.findByText("AL");
  });

  it("renders a breadcrumb trail with links and a current page", async () => {
    server.use(...signIn());
    renderShell({
      title: "Thread",
      breadcrumbs: [
        { label: "Channels", href: "/dashboard" },
        { label: "General", href: "/channels/general" },
        { label: "Thread" },
      ],
    });

    const trail = screen.getByRole("navigation", { name: "breadcrumb" });
    expect(
      within(trail).getByRole("link", { name: "Channels" }),
    ).toHaveAttribute("href", "/dashboard");
    expect(
      within(trail).getByRole("link", { name: "General" }),
    ).toHaveAttribute("href", "/channels/general");
    expect(within(trail).getByText("Thread")).toHaveAttribute(
      "aria-current",
      "page",
    );
    await screen.findByText("AL");
  });

  it("shows a crumb without an href as plain text", async () => {
    server.use(...signIn());
    renderShell({
      breadcrumbs: [
        { label: "Admin" },
        { label: "Users", href: "/admin/users" },
      ],
    });

    const trail = screen.getByRole("navigation", { name: "breadcrumb" });
    expect(within(trail).getByText("Admin")).not.toHaveAttribute("href");
    expect(
      within(trail).getByRole("link", { name: "Users" }),
    ).toBeInTheDocument();
    await screen.findByText("AL");
  });

  it("shows only the primary navigation to members without admin permissions", async () => {
    server.use(...signIn());
    renderShell();

    await screen.findByText("AL");
    expect(
      screen.queryByRole("link", { name: "AI workflows" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Channels" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Account" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Users" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Roles" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("link", { name: "Permissions" }),
    ).not.toBeInTheDocument();
  });

  it.each([
    ["users:read", "Users"],
    ["roles:read", "Roles"],
    ["permissions:read", "Permissions"],
  ])(
    "shows only the authorized admin link for %s",
    async (permission, targetLabel) => {
      server.use(
        ...signIn({ permissions: [makePermission({ name: permission })] }),
      );
      renderShell();

      expect(
        await screen.findByRole("link", { name: targetLabel }),
      ).toBeInTheDocument();
      for (const label of ["Users", "Roles", "Permissions"]) {
        if (label !== targetLabel) {
          expect(
            screen.queryByRole("link", { name: label }),
          ).not.toBeInTheDocument();
        }
      }
    },
  );

  it("shows the admin links to administrators", async () => {
    server.use(...signInAsAdmin());
    renderShell();

    expect(
      await screen.findByRole("link", { name: "Users" }),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Channels" })).toBeInTheDocument();
  });

  it("highlights the link for the current section", async () => {
    mocks.router.pathname = "/admin/users/7";
    try {
      server.use(...signInAsAdmin());
      renderShell();

      expect(await screen.findByRole("link", { name: "Users" })).toHaveClass(
        "bg-accent",
      );
      expect(screen.getByRole("link", { name: "Roles" })).not.toHaveClass(
        "bg-accent",
      );
    } finally {
      mocks.router.pathname = "/dashboard";
    }
  });

  it("opens the account menu with the user's details", async () => {
    const user = makeUser({ name: "Grace Hopper", email: "grace@example.com" });
    server.use(...signIn({ user }));
    renderShell();

    await screen.findByText("GH");
    await openAccountMenu();

    const menu = await screen.findByRole("menu");
    expect(within(menu).getByText("Grace Hopper")).toBeInTheDocument();
    expect(within(menu).getByText("grace@example.com")).toBeInTheDocument();
    expect(
      within(menu).getByRole("menuitem", { name: "Account" }),
    ).toHaveAttribute("href", "/account");
  });

  it("uses the first and last initials of the name", async () => {
    server.use(
      ...signIn({ user: makeUser({ name: "Grace Brewster Hopper" }) }),
    );
    renderShell();

    expect(await screen.findByText("GH")).toBeInTheDocument();
  });

  it("uses a single initial for a single-word name", async () => {
    server.use(...signIn({ user: makeUser({ name: "Ada" }) }));
    renderShell();

    expect(await screen.findByText("A")).toBeInTheDocument();
  });

  it("offers sign-in instead of account actions when no one is signed in", async () => {
    renderShell();

    expect(await screen.findByRole("link", { name: "Sign in" })).toBeVisible();
    expect(
      screen.queryByRole("button", { name: "Account menu" }),
    ).not.toBeInTheDocument();
  });

  it("clears local auth immediately while server sign-out is pending", async () => {
    let finishLogout: () => void = () => undefined;
    let logoutStarted: () => void = () => undefined;
    const logoutRequest = new Promise<void>((resolve) => {
      logoutStarted = resolve;
    });
    const logoutResponse = new Promise<void>((resolve) => {
      finishLogout = resolve;
    });
    server.use(
      ...signIn(),
      http.post(apiUrl("/v1/logout"), async () => {
        logoutStarted();
        await logoutResponse;
        return new HttpResponse(null, { status: 204 });
      }),
    );
    renderShell();

    await screen.findByText("AL");
    await openAccountMenu();
    await userEvent.click(
      await screen.findByRole("menuitem", { name: "Sign out" }),
    );

    await logoutRequest;
    expect(window.localStorage.getItem("ignite.token")).toBeNull();
    expect(mocks.router.replace).toHaveBeenCalledWith("/login");

    finishLogout();
    await waitFor(() => {
      expect(screen.getByRole("link", { name: "Sign in" })).toBeVisible();
    });
  });

  it("still signs out locally when the server rejects the sign-out", async () => {
    server.use(
      ...signIn(),
      jsonHandler(
        "post",
        "/v1/logout",
        { code: "server_error", message: "Down" },
        500,
      ),
    );
    renderShell();

    await screen.findByText("AL");
    await openAccountMenu();
    await userEvent.click(
      await screen.findByRole("menuitem", { name: "Sign out" }),
    );

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/login");
    });
    expect(window.localStorage.getItem("ignite.token")).toBeNull();
  });

  it("opens the mobile navigation sheet and closes it after choosing a link", async () => {
    server.use(
      ...signIn({
        permissions: [makePermission({ name: "workflows:read" })],
      }),
    );
    renderShell();

    await userEvent.click(
      screen.getByRole("button", { name: "Open navigation" }),
    );

    const sheet = await screen.findByRole("dialog");
    await within(sheet).findByRole("link", { name: "AI workflows" });
    expect(
      within(sheet).getByText("Navigate the workspace."),
    ).toBeInTheDocument();

    const stopNavigation = (event: MouseEvent) => {
      if (event.target instanceof Element && event.target.closest("a")) {
        event.preventDefault();
      }
    };
    document.addEventListener("click", stopNavigation, true);
    try {
      await userEvent.click(
        within(sheet).getByRole("link", { name: "AI workflows" }),
      );
    } finally {
      document.removeEventListener("click", stopNavigation, true);
    }

    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  });

  it("highlights the mobile link for the current section", async () => {
    mocks.router.pathname = "/workflows";
    try {
      server.use(
        ...signIn({
          permissions: [
            makePermission({ name: "channels:read" }),
            makePermission({ name: "workflows:read" }),
          ],
        }),
      );
      renderShell();

      await userEvent.click(
        screen.getByRole("button", { name: "Open navigation" }),
      );

      const sheet = await screen.findByRole("dialog");
      await within(sheet).findByRole("link", { name: "AI workflows" });
      expect(
        within(sheet).getByRole("link", { name: "AI workflows" }),
      ).toHaveClass("bg-secondary");
      expect(
        within(sheet).getByRole("link", { name: "Channels" }),
      ).not.toHaveClass("bg-secondary");
    } finally {
      mocks.router.pathname = "/dashboard";
    }
  });

  it("opens the jump menu with Ctrl+K and goes to a channel", async () => {
    server.use(
      ...signIn({
        permissions: [makePermission({ name: "channels:read" })],
      }),
      getJson(
        "/v1/channels",
        collection([makeChannel({ name: "General", slug: "general" })]),
      ),
    );
    renderShell();
    await screen.findByRole("link", { name: "Channels" });

    await userEvent.keyboard("{Control>}k{/Control}");

    const dialog = await screen.findByRole("dialog");
    await userEvent.click(await within(dialog).findByText("General"));
    expect(mocks.router.push).toHaveBeenCalledWith("/channels/general");
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  });

  it("opens the jump menu from the header and goes to a page", async () => {
    server.use(
      ...signIn({
        permissions: [makePermission({ name: "workflows:read" })],
      }),
      getJson("/v1/channels", collection([])),
    );
    renderShell();
    await screen.findByRole("link", { name: "AI workflows" });

    await userEvent.click(screen.getByRole("button", { name: /Jump to/ }));
    const dialog = await screen.findByRole("dialog");
    await userEvent.click(await within(dialog).findByText("AI workflows"));

    expect(mocks.router.push).toHaveBeenCalledWith("/workflows");
  });

  it("does not load channel suggestions without channels:read", async () => {
    const requested = vi.fn();
    server.use(
      ...signIn({
        permissions: [makePermission({ name: "channels:create" })],
      }),
      http.get(apiUrl("/v1/channels"), () => {
        requested();
        return HttpResponse.json(collection([]));
      }),
    );
    renderShell();
    await screen.findByRole("link", { name: "Channels" });

    await userEvent.click(screen.getByRole("button", { name: /Jump to/ }));
    const dialog = await screen.findByRole("dialog");
    expect(within(dialog).getByRole("group", { name: "Pages" })).toBeVisible();
    expect(requested).not.toHaveBeenCalled();
  });

  it("shows the keyboard shortcuts with ? and from the jump menu", async () => {
    server.use(...signIn(), getJson("/v1/channels", collection([])));
    renderShell();
    await screen.findByText("AL");

    await userEvent.keyboard("?");
    expect(
      await screen.findByRole("heading", { name: "Keyboard shortcuts" }),
    ).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });

    await userEvent.keyboard("{Control>}k{/Control}");
    await userEvent.click(
      await screen.findByRole("option", { name: "Keyboard shortcuts" }),
    );
    expect(
      await screen.findByRole("heading", { name: "Keyboard shortcuts" }),
    ).toBeInTheDocument();
  });

  it("does not open the shortcuts while typing in a field", async () => {
    server.use(...signIn(), getJson("/v1/channels", collection([])));
    render(
      <AuthProvider>
        <AppShell title="Channels">
          <input aria-label="Plain field" />
        </AppShell>
      </AuthProvider>,
    );
    await screen.findByText("AL");

    await userEvent.type(screen.getByLabelText("Plain field"), "?");

    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });
});
