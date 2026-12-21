import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import {
  Breadcrumb,
  BreadcrumbEllipsis,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "@/components/ui/breadcrumb";

function Trail() {
  return (
    <Breadcrumb>
      <BreadcrumbList>
        <BreadcrumbItem>
          <BreadcrumbLink href="/">Home</BreadcrumbLink>
        </BreadcrumbItem>
        <BreadcrumbSeparator />
        <BreadcrumbItem>
          <BreadcrumbEllipsis />
        </BreadcrumbItem>
        <BreadcrumbSeparator>/</BreadcrumbSeparator>
        <BreadcrumbItem>
          <BreadcrumbPage>Projects</BreadcrumbPage>
        </BreadcrumbItem>
      </BreadcrumbList>
    </Breadcrumb>
  );
}

describe("Breadcrumb", () => {
  it("renders a labelled navigation landmark", () => {
    render(<Trail />);

    const nav = screen.getByRole("navigation", { name: "breadcrumb" });
    expect(nav).toHaveAttribute("data-slot", "breadcrumb");
    expect(nav.tagName).toBe("NAV");
  });

  it("renders the list and items as an ordered list", () => {
    render(<Trail />);

    const list = screen.getByRole("list");
    expect(list.tagName).toBe("OL");
    expect(list).toHaveAttribute("data-slot", "breadcrumb-list");
    expect(within(list).getAllByRole("listitem")).toHaveLength(3);
    expect(screen.getAllByRole("listitem")[0]).toHaveAttribute(
      "data-slot",
      "breadcrumb-item",
    );
  });

  it("renders links that navigate to their href", () => {
    render(<Trail />);

    const link = screen.getByRole("link", { name: "Home" });
    expect(link).toHaveAttribute("href", "/");
    expect(link).toHaveAttribute("data-slot", "breadcrumb-link");
    expect(link).toHaveClass("hover:text-foreground");
  });

  it("marks the current page with aria-current and disables it", () => {
    render(<Trail />);

    const page = screen.getByRole("link", { name: "Projects" });
    expect(page).toHaveAttribute("aria-current", "page");
    expect(page).toHaveAttribute("aria-disabled", "true");
    expect(page).toHaveAttribute("data-slot", "breadcrumb-page");
    expect(page).toHaveClass("text-foreground");
    expect(page.tagName).toBe("SPAN");
  });

  it("renders the default chevron separator and hides it from assistive tech", () => {
    const { container } = render(<Trail />);

    const separators = container.querySelectorAll(
      '[data-slot="breadcrumb-separator"]',
    );
    expect(separators).toHaveLength(2);
    expect(separators[0]).toHaveAttribute("role", "presentation");
    expect(separators[0]).toHaveAttribute("aria-hidden", "true");
    expect(separators[0].querySelector("svg")).toBeInTheDocument();
  });

  it("renders custom separator content in place of the chevron", () => {
    const { container } = render(<Trail />);

    const custom = container.querySelectorAll(
      '[data-slot="breadcrumb-separator"]',
    )[1];
    expect(custom).toHaveTextContent("/");
    expect(custom.querySelector("svg")).not.toBeInTheDocument();
  });

  it("renders the ellipsis with a screen-reader label", () => {
    const { container } = render(<Trail />);

    const ellipsis = container.querySelector(
      '[data-slot="breadcrumb-ellipsis"]',
    );
    expect(ellipsis).toHaveAttribute("role", "presentation");
    expect(ellipsis).toHaveAttribute("aria-hidden", "true");
    expect(ellipsis?.querySelector("svg")).toBeInTheDocument();
    expect(screen.getByText("More")).toHaveClass("sr-only");
  });

  it("merges custom class names on every part", () => {
    const { container } = render(
      <Breadcrumb className="nav-extra">
        <BreadcrumbList className="list-extra">
          <BreadcrumbItem className="item-extra">
            <BreadcrumbLink className="link-extra" href="/x">
              X
            </BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator className="sep-extra" />
          <BreadcrumbItem>
            <BreadcrumbPage className="page-extra">Y</BreadcrumbPage>
          </BreadcrumbItem>
          <BreadcrumbItem>
            <BreadcrumbEllipsis className="ellipsis-extra" />
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>,
    );

    expect(screen.getByRole("navigation")).toHaveClass("nav-extra");
    expect(screen.getByRole("list")).toHaveClass("list-extra");
    expect(container.querySelector(".item-extra")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "X" })).toHaveClass("link-extra");
    expect(container.querySelector(".sep-extra")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Y" })).toHaveClass("page-extra");
    expect(container.querySelector(".ellipsis-extra")).toBeInTheDocument();
  });

  it("renders its child link element when asChild is set", () => {
    render(
      <Breadcrumb>
        <BreadcrumbList>
          <BreadcrumbItem>
            <BreadcrumbLink asChild className="styled">
              <a href="/projects">Projects</a>
            </BreadcrumbLink>
          </BreadcrumbItem>
        </BreadcrumbList>
      </Breadcrumb>,
    );

    const link = screen.getByRole("link", { name: "Projects" });
    expect(link).toHaveAttribute("href", "/projects");
    expect(link).toHaveAttribute("data-slot", "breadcrumb-link");
    expect(link).toHaveClass("styled");
  });
});
