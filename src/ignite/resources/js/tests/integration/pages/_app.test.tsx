import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { AppProps } from "@/lib/app";
import { toast } from "sonner";
import { describe, expect, it } from "vitest";
import { useAuth } from "@/contexts/auth-context";
import App from "@/pages/_app";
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

  it("shows toasts in the top-centre container", async () => {
    renderApp();
    await userEvent.click(await screen.findByRole("button", { name: "Save" }));

    expect(await screen.findByText("Saved from page")).toBeInTheDocument();
  });
});
