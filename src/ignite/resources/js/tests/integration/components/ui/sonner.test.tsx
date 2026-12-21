import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ThemeProvider } from "@/lib/theme";
import { describe, expect, it, vi } from "vitest";
import { toast } from "sonner";
import { Toaster } from "@/components/ui/sonner";

function renderToaster(props: Parameters<typeof Toaster>[0] = {}) {
  return render(<Toaster {...props} />);
}

describe("Toaster", () => {
  it("renders the notification region labelled for assistive tech", () => {
    const { container } = renderToaster();

    const region = container.querySelector("section");
    expect(region).toBeInTheDocument();
    expect(region).toHaveAttribute(
      "aria-label",
      expect.stringContaining("Notifications"),
    );
  });

  it("applies the app's class names to the toaster list once a toast is shown", async () => {
    renderToaster();

    toast("Classes");

    const list = await waitFor(() => {
      const element = document.querySelector("[data-sonner-toaster]");
      expect(element).toBeInTheDocument();
      return element;
    });
    expect(list).toHaveClass("toaster", "group");
  });

  it("follows the forced theme from the theme provider", async () => {
    render(
      <ThemeProvider attribute="class" defaultTheme="dark" enableSystem={false}>
        <Toaster />
      </ThemeProvider>,
    );

    toast("Themed");

    expect(await screen.findByText("Themed")).toBeInTheDocument();
    expect(document.querySelector("[data-sonner-toaster]")).toHaveAttribute(
      "data-sonner-theme",
      "dark",
    );
  });

  it("uses the explicit theme prop when one is passed", async () => {
    renderToaster({ theme: "light" });

    toast("Light");

    expect(await screen.findByText("Light")).toBeInTheDocument();
    expect(document.querySelector("[data-sonner-toaster]")).toHaveAttribute(
      "data-sonner-theme",
      "light",
    );
  });

  it("shows a plain toast message", async () => {
    renderToaster();

    toast("Saved your changes");

    expect(await screen.findByText("Saved your changes")).toBeInTheDocument();
  });

  it("shows success, error, info, warning and loading toasts with their icons", async () => {
    renderToaster();

    toast.success("Success message");
    toast.error("Error message");
    toast.info("Info message");
    toast.warning("Warning message");
    toast.loading("Loading message");

    await screen.findByText("Success message");
    await screen.findByText("Error message");
    await screen.findByText("Info message");
    await screen.findByText("Warning message");
    await screen.findByText("Loading message");

    const successToast = screen.getByText("Success message").closest("li");
    expect(successToast?.querySelector("svg")).toBeInTheDocument();
    expect(successToast?.querySelector("svg")).toHaveClass("size-4");

    const loadingToast = screen.getByText("Loading message").closest("li");
    expect(loadingToast?.querySelector("svg")).toHaveClass("animate-spin");
  });

  it("renders a toast's description", async () => {
    renderToaster();

    toast("Upload complete", { description: "report.pdf is ready" });

    expect(await screen.findByText("report.pdf is ready")).toBeInTheDocument();
  });

  it("runs an action button and dismisses the toast", async () => {
    const onAction = vi.fn();
    renderToaster();

    toast("Item deleted", {
      action: { label: "Undo", onClick: onAction },
    });

    await userEvent.click(await screen.findByRole("button", { name: "Undo" }));

    expect(onAction).toHaveBeenCalledTimes(1);
    await waitFor(() => {
      expect(screen.queryByText("Item deleted")).not.toBeInTheDocument();
    });
  });

  it("can be dismissed by the close button", async () => {
    renderToaster();

    toast("Closable", { closeButton: true });

    await userEvent.click(
      await screen.findByRole("button", { name: "Close toast" }),
    );

    await waitFor(() => {
      expect(screen.queryByText("Closable")).not.toBeInTheDocument();
    });
  });

  it("applies the toast class names from toastOptions", async () => {
    renderToaster();

    toast("Styled");

    const toastItem = (await screen.findByText("Styled")).closest("li");
    expect(toastItem).toHaveClass("cn-toast");
  });
});
