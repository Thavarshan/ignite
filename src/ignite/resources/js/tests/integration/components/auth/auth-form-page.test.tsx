import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ReactElement, SubmitEvent } from "react";
import { HeadManagerContext } from "@/lib/head";
import { describe, expect, it, vi } from "vitest";
import { AuthFormPage } from "@/components/auth/auth-form-page";

interface Options {
  checking?: boolean;
  nextPath?: string | null;
  formError?: string | null;
  submitting?: boolean;
}

function renderPage({
  checking = false,
  nextPath = null,
  formError = null,
  submitting = false,
}: Options = {}) {
  const onSubmit = vi.fn((event: SubmitEvent<HTMLFormElement>) => {
    event.preventDefault();
  });
  const titles: string[] = [];
  const headManager = {
    mountedInstances: new Set(),
    updateHead: (elements: ReactElement[]) => {
      const title = elements.find((element) => element.type === "title") as
        | ReactElement<{ children?: unknown }>
        | undefined;
      if (typeof title?.props.children === "string") {
        titles.push(title.props.children);
      }
    },
  };
  const { container } = render(
    <HeadManagerContext.Provider value={headManager}>
      <AuthFormPage
        checking={checking}
        pageTitle="Sign in | Ignite"
        title="Welcome back"
        description="Sign in to continue."
        footerPrompt="New here?"
        footerLinkLabel="Create an account"
        footerPath="/register"
        nextPath={nextPath}
        formError={formError}
        submitting={submitting}
        submitLabel="Sign in"
        pendingLabel="Signing in..."
        onSubmit={onSubmit}
      >
        <label>
          Email
          <input name="email" required />
        </label>
      </AuthFormPage>
    </HeadManagerContext.Provider>,
  );
  return { onSubmit, container, title: () => titles.at(-1) };
}

describe("AuthFormPage", () => {
  it("shows a loader while the session is being checked", () => {
    renderPage({ checking: true });

    expect(screen.getByRole("status")).toHaveTextContent(
      "Checking your session...",
    );
    expect(screen.queryByRole("heading")).not.toBeInTheDocument();
    expect(screen.queryByRole("button")).not.toBeInTheDocument();
  });

  it("shows the heading, description and form fields", () => {
    renderPage();

    expect(
      screen.getByRole("heading", { name: "Welcome back" }),
    ).toBeInTheDocument();
    expect(screen.getAllByText("Sign in to continue.")[0]).toBeVisible();
    expect(screen.getByLabelText("Email")).toBeInTheDocument();
    expect(screen.queryByRole("status")).not.toBeInTheDocument();
  });

  it("shows the brand and two-column authentication layout", () => {
    const { container } = renderPage();

    expect(screen.getByRole("link", { name: "Ignite" })).toHaveAttribute(
      "href",
      "/",
    );
    expect(container.querySelector("main")?.children).toHaveLength(2);
    expect(
      screen.getByRole("complementary", { name: "What Ignite offers" }),
    ).toBeInTheDocument();
  });

  it("sets the document title", () => {
    const { title } = renderPage();

    expect(title()).toBe("Sign in | Ignite");
  });

  it("links to the other auth page without a next path", () => {
    renderPage();

    expect(
      screen.getByRole("link", { name: "Create an account" }),
    ).toHaveAttribute("href", "/register");
    expect(screen.getByText("New here?")).toBeInTheDocument();
  });

  it("carries the next path into the footer link", () => {
    renderPage({ nextPath: "/admin/users" });

    expect(
      screen.getByRole("link", { name: "Create an account" }),
    ).toHaveAttribute("href", "/register?next=%2Fadmin%2Fusers");
  });

  it("shows the form error when there is one", () => {
    renderPage({ formError: "Wrong password." });

    expect(screen.getByRole("alert")).toHaveTextContent("Wrong password.");
  });

  it("hides the alert when there is no form error", () => {
    renderPage({ formError: null });

    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("submits the form even when a required field is empty", async () => {
    const { onSubmit } = renderPage();

    await userEvent.click(screen.getByRole("button", { name: "Sign in" }));

    expect(onSubmit).toHaveBeenCalledTimes(1);
  });

  it("shows the pending label with a spinner and disables submit while submitting", () => {
    const { container } = renderPage({ submitting: true });

    const button = screen.getByRole("button", { name: "Signing in..." });
    expect(button).toBeDisabled();
    expect(container.querySelector("svg.animate-spin")).not.toBeNull();
    expect(
      screen.queryByRole("button", { name: "Sign in" }),
    ).not.toBeInTheDocument();
  });

  it("uses the regular submit label when idle", () => {
    const { container } = renderPage();

    expect(screen.getByRole("button", { name: "Sign in" })).toBeEnabled();
    expect(container.querySelector("svg.animate-spin")).toBeNull();
  });
});
