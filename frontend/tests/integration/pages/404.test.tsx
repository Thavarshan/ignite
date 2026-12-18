import { screen, waitFor } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import NotFoundPage from "@/pages/404";
import { renderPage } from "./helpers/render-page";

describe("404 page", () => {
  it("explains that the page does not exist", () => {
    renderPage(<NotFoundPage />);

    expect(
      screen.getByRole("heading", { name: "Page not found" }),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        "The page you are looking for does not exist or has moved.",
      ),
    ).toBeInTheDocument();
  });

  it("links back to the home page and sets the title", async () => {
    const page = renderPage(<NotFoundPage />);

    expect(screen.getByRole("link", { name: "Back to home" })).toHaveAttribute(
      "href",
      "/",
    );
    await waitFor(() => {
      expect(page.title()).toBe("Page not found · Ignite");
    });
  });
});
