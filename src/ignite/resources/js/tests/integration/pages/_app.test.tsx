import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { AppProps } from "@/lib/app";
import { toast } from "sonner";
import { describe, expect, it } from "vitest";
import { http, HttpResponse } from "msw";
import { useAuth } from "@/contexts/auth-context";
import { apiRequest } from "@/lib/api/client";
import { RouterProvider } from "@/lib/router";
import App from "@/pages/_app";
import { apiUrl, errorBody } from "../../support/api";
import { signIn } from "../../support/session";
import { server } from "../../support/server";

function Probe() {
  const { status } = useAuth();
  return (
    <>
      <p>Status: {status}</p>
      <button
        type="button"
        onClick={() => {
          toast.success("Saved from page");
        }}
      >
        Save
      </button>
    </>
  );
}

function ExpiringSessionProbe() {
  const { status, token } = useAuth();
  return (
    <>
      <p>Status: {status}</p>
      <button
        type="button"
        disabled={!token}
        onClick={() => {
          void apiRequest("/v1/expired-session", { token }).catch(
            () => undefined,
          );
        }}
      >
        Load protected data
      </button>
    </>
  );
}

function renderApp() {
  const props = { Component: Probe, pageProps: {} } as unknown as AppProps;
  return render(<App {...props} />);
}

describe("App", () => {
  it("renders the page inside the auth provider for a visitor", async () => {
    renderApp();

    expect(await screen.findByText("Status: unauthenticated")).toBeVisible();
  });

  it("restores the saved session before the page renders", async () => {
    server.use(...signIn());
    renderApp();

    expect(await screen.findByText("Status: authenticated")).toBeVisible();
  });

  it("clears an expired token and redirects to login with the current path", async () => {
    window.history.replaceState(null, "", "/tickets?status=open");
    server.use(
      ...signIn(),
      http.get(apiUrl("/v1/expired-session"), () =>
        HttpResponse.json(errorBody("unauthorized", "Token expired."), {
          status: 401,
        }),
      ),
    );
    const props = {
      Component: ExpiringSessionProbe,
      pageProps: {},
    } as unknown as AppProps;

    render(
      <RouterProvider>
        <App {...props} />
      </RouterProvider>,
    );

    await userEvent.click(
      await screen.findByRole("button", { name: "Load protected data" }),
    );

    expect(await screen.findByText("Status: unauthenticated")).toBeVisible();
    await waitFor(() => {
      expect(window.location.pathname).toBe("/login");
      expect(window.location.search).toBe(
        "?next=%2Ftickets%3Fstatus%3Dopen",
      );
    });
  });

  it("does not redirect again when an authenticated request expires on login", async () => {
    window.history.replaceState(null, "", "/login?next=%2Fdashboard");
    server.use(
      ...signIn(),
      http.get(apiUrl("/v1/expired-session"), () =>
        HttpResponse.json(errorBody("unauthorized", "Token expired."), {
          status: 401,
        }),
      ),
    );
    const props = {
      Component: ExpiringSessionProbe,
      pageProps: {},
    } as unknown as AppProps;

    render(
      <RouterProvider>
        <App {...props} />
      </RouterProvider>,
    );

    await userEvent.click(
      await screen.findByRole("button", { name: "Load protected data" }),
    );

    expect(await screen.findByText("Status: unauthenticated")).toBeVisible();
    expect(window.location.pathname).toBe("/login");
    expect(window.location.search).toBe("?next=%2Fdashboard");
  });

  it("does not use an auth-only path as the return destination", async () => {
    window.history.replaceState(null, "", "/register");
    server.use(
      ...signIn(),
      http.get(apiUrl("/v1/expired-session"), () =>
        HttpResponse.json(errorBody("unauthorized", "Token expired."), {
          status: 401,
        }),
      ),
    );
    const props = {
      Component: ExpiringSessionProbe,
      pageProps: {},
    } as unknown as AppProps;

    render(
      <RouterProvider>
        <App {...props} />
      </RouterProvider>,
    );

    await userEvent.click(
      await screen.findByRole("button", { name: "Load protected data" }),
    );

    expect(await screen.findByText("Status: unauthenticated")).toBeVisible();
    await waitFor(() => {
      expect(window.location.pathname).toBe("/login");
      expect(window.location.search).toBe("");
    });
  });

  it("shows toasts in the top-centre container", async () => {
    renderApp();
    await userEvent.click(await screen.findByRole("button", { name: "Save" }));

    expect(await screen.findByText("Saved from page")).toBeInTheDocument();
  });
});
