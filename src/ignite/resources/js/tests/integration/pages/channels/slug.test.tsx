import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { beforeEach, describe, expect, it, vi } from "vitest";
import ChannelPage from "@/pages/channels/[slug]";
import { apiUrl, errorBody, getJson, jsonHandler } from "../../../support/api";
import {
  collection,
  makeChannel,
  makePermission,
  makeThread,
  makeUser,
} from "../../../support/fixtures";
import { server } from "../../../support/server";
import {
  signIn as signInSession,
  signInAsAdmin,
} from "../../../support/session";
import { readBody, renderPage } from "../helpers/render-page";

const mocks = vi.hoisted(() => ({
  router: {
    pathname: "/channels/[slug]",
    asPath: "/channels/general",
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
      makePermission({ name: "threads:read" }),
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

const firstThread = makeThread({
  id: 10,
  slug: "first-thread",
  title: "First thread",
  channel_slug: "general",
});
const questionThread = makeThread({
  id: 11,
  slug: "a-question",
  title: "A question",
  channel_slug: "general",
  author: makeUser({ id: 2, name: "Grace Hopper", username: "grace" }),
  assigned_to: { id: 3, name: "Linus Torvalds", username: "linus" },
});

function pageOfThreads(count: number) {
  return Array.from({ length: count }, (_, index) =>
    makeThread({
      id: 100 + index,
      slug: `bulk-${index + 1}`,
      title: `Bulk thread ${index + 1}`,
      channel_slug: "general",
    }),
  );
}

/**
 * Serves the channel's thread pages and records the offset of each request.
 */
function threadsHandler(pages: Record<string, unknown[]>) {
  const offsets: string[] = [];
  const handler = http.get(
    apiUrl("/v1/channels/general/threads"),
    ({ request }) => {
      const offset = new URL(request.url).searchParams.get("offset") ?? "0";
      offsets.push(offset);
      return HttpResponse.json(collection(pages[offset] ?? []));
    },
  );
  return { handler, offsets };
}

/**
 * Signs in as a member who may create threads but nothing else.
 */
function signInAsPoster() {
  return signIn({
    user: makeUser({ id: 9, username: "poster", name: "Pat Poster" }),
    permissions: [
      makePermission({ name: "channels:read" }),
      makePermission({ name: "threads:read" }),
      makePermission({ name: "threads:create" }),
    ],
  });
}

describe("channel page", () => {
  beforeEach(() => {
    mocks.router.asPath = "/channels/general";
    mocks.router.query = { slug: "general" };
    mocks.router.replace.mockClear();
    mocks.router.push.mockClear();
  });

  it("sends visitors to sign in and returns them to the channel", async () => {
    renderPage(<ChannelPage />);

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith({
        pathname: "/login",
        query: { next: "/channels/general" },
      });
    });
  });

  it("does not request a channel without channels:read", async () => {
    const requested = vi.fn();
    server.use(
      ...signInSession({
        permissions: [makePermission({ name: "threads:create" })],
      }),
      http.get(apiUrl("/v1/channels/general"), () => {
        requested();
        return HttpResponse.json(general);
      }),
      http.get(apiUrl("/v1/channels/general/threads"), () => {
        requested();
        return HttpResponse.json(collection([firstThread]));
      }),
    );
    renderPage(<ChannelPage />);

    expect(
      await screen.findByText("You do not have access to this page"),
    ).toBeVisible();
    expect(requested).not.toHaveBeenCalled();
  });

  it("does not request channel threads without threads:read", async () => {
    const listed = vi.fn();
    server.use(
      ...signInSession({
        permissions: [makePermission({ name: "channels:read" })],
      }),
      getJson("/v1/channels/general", general),
      http.get(apiUrl("/v1/channels/general/threads"), () => {
        listed();
        return HttpResponse.json(collection([firstThread]));
      }),
    );
    renderPage(<ChannelPage />);

    expect(await screen.findByRole("heading", { name: "General" })).toBeVisible();
    expect(
      await screen.findByText("You do not have access to this page"),
    ).toBeVisible();
    expect(listed).not.toHaveBeenCalled();
  });

  it("shows the channel with its description, breadcrumb, and threads", async () => {
    const { handler } = threadsHandler({ "0": [firstThread, questionThread] });
    server.use(...signIn(), getJson("/v1/channels/general", general), handler);
    const page = renderPage(<ChannelPage />);

    expect(
      await screen.findByRole("heading", { name: "General" }),
    ).toBeVisible();
    expect(screen.getByText("Everything else.")).toBeInTheDocument();
    expect(
      within(screen.getByRole("navigation", { name: "breadcrumb" })).getByRole(
        "link",
        { name: "Channels" },
      ),
    ).toHaveAttribute("href", "/dashboard");
    expect(
      await screen.findByRole("link", { name: "First thread" }),
    ).toHaveAttribute("href", "/threads/first-thread");
    expect(screen.getByRole("link", { name: "Grace Hopper" })).toHaveAttribute(
      "href",
      "/users/grace",
    );
    expect(screen.getByText("With Linus Torvalds")).toBeInTheDocument();
    await waitFor(() => {
      expect(page.title()).toBe("General · Ignite");
    });
  });

  it("shows a friendly empty state when the channel has no threads", async () => {
    const { handler, offsets } = threadsHandler({ "0": [] });
    server.use(...signIn(), getJson("/v1/channels/general", general), handler);
    renderPage(<ChannelPage />);

    await screen.findByRole("heading", { name: "General" });
    await waitFor(() => {
      expect(offsets).toEqual(["0"]);
    });
    expect(
      await screen.findByText("The first word is yours"),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "No threads here yet. Start one and the conversation begins.",
      ),
    ).toBeInTheDocument();
  });

  it("explains when the channel does not exist", async () => {
    const { handler } = threadsHandler({ "0": [] });
    server.use(
      ...signIn(),
      jsonHandler(
        "get",
        "/v1/channels/general",
        errorBody("not_found", "No such channel."),
        404,
      ),
      handler,
    );
    renderPage(<ChannelPage />);

    expect(
      await screen.findByText("We could not find that channel"),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Browse all channels" }),
    ).toHaveAttribute("href", "/dashboard");
    expect(
      screen.queryByRole("heading", { name: "General" }),
    ).not.toBeInTheDocument();
  });

  it("shows the error and retries both requests when the channel cannot be loaded", async () => {
    let channelAttempts = 0;
    let threadAttempts = 0;
    server.use(
      ...signIn(),
      http.get(apiUrl("/v1/channels/general"), () => {
        channelAttempts += 1;
        if (channelAttempts === 1) {
          return HttpResponse.json(
            errorBody("server_error", "The channel service is down."),
            { status: 500 },
          );
        }
        return HttpResponse.json(general);
      }),
      http.get(apiUrl("/v1/channels/general/threads"), () => {
        threadAttempts += 1;
        return HttpResponse.json(collection([firstThread]));
      }),
    );
    renderPage(<ChannelPage />);

    expect(
      await screen.findByText("The channel service is down."),
    ).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));

    expect(
      await screen.findByRole("heading", { name: "General" }),
    ).toBeVisible();
    expect(channelAttempts).toBe(2);
    expect(threadAttempts).toBeGreaterThanOrEqual(2);
  });

  it("shows the thread list error with a retry when threads cannot be loaded", async () => {
    let attempts = 0;
    server.use(
      ...signIn(),
      getJson("/v1/channels/general", general),
      http.get(apiUrl("/v1/channels/general/threads"), () => {
        attempts += 1;
        if (attempts === 1) {
          return HttpResponse.json(
            errorBody("server_error", "Threads are unavailable."),
            { status: 500 },
          );
        }
        return HttpResponse.json(collection([firstThread]));
      }),
    );
    renderPage(<ChannelPage />);

    expect(
      await screen.findByText("Threads are unavailable."),
    ).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));

    expect(
      await screen.findByRole("link", { name: "First thread" }),
    ).toBeVisible();
    expect(attempts).toBe(2);
  });

  it("pages through threads twenty at a time", async () => {
    const { handler, offsets } = threadsHandler({
      "0": pageOfThreads(20),
      "20": [questionThread],
    });
    server.use(...signIn(), getJson("/v1/channels/general", general), handler);
    renderPage(<ChannelPage />);

    expect(await screen.findByText("Bulk thread 20")).toBeInTheDocument();
    await userEvent.click(
      screen.getByRole("link", { name: "Go to next page" }),
    );

    expect(await screen.findByText("A question")).toBeInTheDocument();
    expect(screen.queryByText("Bulk thread 1")).not.toBeInTheDocument();

    await userEvent.click(
      screen.getByRole("link", { name: "Go to previous page" }),
    );

    expect(await screen.findByText("Bulk thread 1")).toBeInTheDocument();
    expect(offsets).toEqual(["0", "20", "0"]);
  });

  it("starts a thread and opens it once it is posted", async () => {
    const bodies: unknown[] = [];
    const { handler } = threadsHandler({ "0": [] });
    server.use(
      ...signInAsPoster(),
      getJson("/v1/channels/general", general),
      handler,
      http.post(apiUrl("/v1/channels/general/threads"), async ({ request }) => {
        bodies.push(await readBody(request));
        return HttpResponse.json(
          makeThread({ slug: "hello-world", title: "Hello world" }),
          { status: 201 },
        );
      }),
    );
    renderPage(<ChannelPage />);
    await screen.findByText("The first word is yours");

    await userEvent.click(
      screen.getByRole("button", { name: "Start a thread" }),
    );
    const dialog = await screen.findByRole("dialog", {
      name: "Start a thread",
    });
    await userEvent.type(
      within(dialog).getByLabelText("Title"),
      "  Hello world ",
    );
    await userEvent.type(
      within(dialog).getByLabelText("Message"),
      "First post.",
    );
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Post thread" }),
    );

    await waitFor(() => {
      expect(mocks.router.push).toHaveBeenCalledWith("/threads/hello-world");
    });
    expect(bodies).toEqual([{ title: "Hello world", body: "First post." }]);
    expect(await screen.findByText("Thread started")).toBeInTheDocument();
  });

  it("keeps the start thread button disabled until a title and message are given", async () => {
    const { handler } = threadsHandler({ "0": [] });
    server.use(
      ...signInAsPoster(),
      getJson("/v1/channels/general", general),
      handler,
    );
    renderPage(<ChannelPage />);
    await screen.findByText("The first word is yours");

    await userEvent.click(
      screen.getByRole("button", { name: "Start a thread" }),
    );
    const dialog = await screen.findByRole("dialog", {
      name: "Start a thread",
    });
    await userEvent.type(
      within(dialog).getByLabelText("Title"),
      "Only a title",
    );

    expect(
      within(dialog).getByRole("button", { name: "Post thread" }),
    ).toBeDisabled();
  });

  it("offers thread creation only to users who hold threads:create", async () => {
    const { handler } = threadsHandler({ "0": [firstThread] });
    server.use(...signIn(), getJson("/v1/channels/general", general), handler);
    renderPage(<ChannelPage />);
    await screen.findByRole("link", { name: "First thread" });

    expect(
      screen.queryByRole("button", { name: "Start a thread" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Edit" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Delete" }),
    ).not.toBeInTheDocument();
  });

  it("lets a member with threads:create start a thread", async () => {
    const { handler } = threadsHandler({ "0": [firstThread] });
    server.use(
      ...signInAsPoster(),
      getJson("/v1/channels/general", general),
      handler,
    );
    renderPage(<ChannelPage />);

    expect(
      await screen.findByRole("button", { name: "Start a thread" }),
    ).toBeVisible();
  });

  it("lets an administrator edit the channel and shows the saved name", async () => {
    const bodies: unknown[] = [];
    let channel = general;
    const { handler } = threadsHandler({ "0": [firstThread] });
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/channels/general"), () =>
        HttpResponse.json(channel),
      ),
      handler,
      http.put(apiUrl("/v1/channels/general"), async ({ request }) => {
        bodies.push(await readBody(request));
        channel = makeChannel({
          ...general,
          name: "Announcements",
          description: null,
        });
        return HttpResponse.json(channel);
      }),
    );
    renderPage(<ChannelPage />);
    await screen.findByRole("heading", { name: "General" });

    await userEvent.click(screen.getByRole("button", { name: "Edit" }));
    const dialog = await screen.findByRole("dialog", { name: "Edit channel" });
    expect(within(dialog).getByLabelText("Name")).toHaveValue("General");
    await userEvent.clear(within(dialog).getByLabelText("Name"));
    await userEvent.type(
      within(dialog).getByLabelText("Name"),
      "Announcements",
    );
    await userEvent.clear(within(dialog).getByLabelText("Description"));
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Save changes" }),
    );

    expect(await screen.findByText("Channel updated")).toBeInTheDocument();
    expect(bodies).toEqual([{ name: "Announcements", description: null }]);
    expect(
      await screen.findByRole("heading", { name: "Announcements" }),
    ).toBeVisible();
  });

  it("deletes the channel after confirmation and returns to the dashboard", async () => {
    const deletes = vi.fn();
    const { handler } = threadsHandler({ "0": [firstThread] });
    server.use(
      ...signInAsAdmin(),
      getJson("/v1/channels/general", general),
      handler,
      http.delete(apiUrl("/v1/channels/general"), () => {
        deletes();
        return new HttpResponse(null, { status: 204 });
      }),
    );
    renderPage(<ChannelPage />);
    await screen.findByRole("heading", { name: "General" });

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    const confirm = await screen.findByRole("alertdialog");
    expect(
      within(confirm).getByText(
        "The channel and every thread in it will be removed. This cannot be undone.",
      ),
    ).toBeInTheDocument();
    await userEvent.click(
      within(confirm).getByRole("button", { name: "Delete" }),
    );

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith("/dashboard");
    });
    expect(deletes).toHaveBeenCalledTimes(1);
  });

  it("shows the API message and re-enables the page when deletion fails", async () => {
    const { handler } = threadsHandler({ "0": [firstThread] });
    server.use(
      ...signInAsAdmin(),
      getJson("/v1/channels/general", general),
      handler,
      jsonHandler(
        "delete",
        "/v1/channels/general",
        errorBody("conflict", "The channel is locked."),
        409,
      ),
    );
    renderPage(<ChannelPage />);
    await screen.findByRole("heading", { name: "General" });

    await userEvent.click(screen.getByRole("button", { name: "Delete" }));
    const confirm = await screen.findByRole("alertdialog");
    await userEvent.click(
      within(confirm).getByRole("button", { name: "Delete" }),
    );

    expect(
      await screen.findByText("The channel is locked."),
    ).toBeInTheDocument();
    expect(mocks.router.replace).not.toHaveBeenCalled();
    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Delete" })).toBeEnabled();
    });
  });

  it("renders without a channel request when the slug is missing", async () => {
    mocks.router.query = {};
    const requested = vi.fn();
    server.use(
      ...signIn(),
      http.all(apiUrl("/v1/*"), () => {
        requested();
        return HttpResponse.json(collection([]));
      }),
    );
    renderPage(<ChannelPage />);

    expect(
      await screen.findByRole("heading", { name: "Channel" }),
    ).toBeVisible();
    expect(requested).not.toHaveBeenCalled();
  });
  it("moves to the new address when a rename changes the channel slug", async () => {
    const { handler } = threadsHandler({ "0": [firstThread] });
    server.use(
      ...signInAsAdmin(),
      http.get(apiUrl("/v1/channels/general"), () =>
        HttpResponse.json(general),
      ),
      handler,
      http.put(apiUrl("/v1/channels/general"), () =>
        HttpResponse.json(
          makeChannel({
            ...general,
            name: "Announcements",
            slug: "announcements",
          }),
        ),
      ),
    );
    renderPage(<ChannelPage />);
    await screen.findByRole("heading", { name: "General" });

    await userEvent.click(screen.getByRole("button", { name: "Edit" }));
    const dialog = await screen.findByRole("dialog", { name: "Edit channel" });
    await userEvent.clear(within(dialog).getByLabelText("Name"));
    await userEvent.type(
      within(dialog).getByLabelText("Name"),
      "Announcements",
    );
    await userEvent.click(
      within(dialog).getByRole("button", { name: "Save changes" }),
    );

    await waitFor(() => {
      expect(mocks.router.replace).toHaveBeenCalledWith(
        "/channels/announcements",
      );
    });
  });
});
