import { act, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ThemeProvider, useTheme } from "@/lib/theme";

function Probe() {
  const { theme, setTheme } = useTheme();
  return (
    <div>
      <span>Theme: {theme ?? "none"}</span>
      <button type="button" onClick={() => {
          setTheme("dark");
        }}>
        Dark
      </button>
      <button type="button" onClick={() => {
          setTheme("light");
        }}>
        Light
      </button>
    </div>
  );
}

describe("ThemeProvider", () => {
  it("provides a default system theme and toggles the dark class", () => {
    document.documentElement.className = "";
    render(
      <ThemeProvider>
        <Probe />
      </ThemeProvider>,
    );

    expect(screen.getByText("Theme: system")).toBeInTheDocument();
    act(() => {
      screen.getByRole("button", { name: "Dark" }).click();
    });
    expect(screen.getByText("Theme: dark")).toBeInTheDocument();
    expect(document.documentElement.classList.contains("dark")).toBe(true);

    act(() => {
      screen.getByRole("button", { name: "Light" }).click();
    });
    expect(document.documentElement.classList.contains("dark")).toBe(false);
  });

  it("honors forcedTheme over local updates", () => {
    document.documentElement.className = "";
    render(
      <ThemeProvider defaultTheme="light" forcedTheme="dark">
        <Probe />
      </ThemeProvider>,
    );

    expect(screen.getByText("Theme: dark")).toBeInTheDocument();
    expect(document.documentElement.classList.contains("dark")).toBe(true);
    act(() => {
      screen.getByRole("button", { name: "Light" }).click();
    });
    expect(screen.getByText("Theme: dark")).toBeInTheDocument();
  });

  it("writes custom attributes instead of the dark class", () => {
    document.documentElement.removeAttribute("data-theme");
    render(
      <ThemeProvider
        attribute="data-theme"
        defaultTheme="light"
        enableSystem={false}
      >
        <Probe />
      </ThemeProvider>,
    );

    expect(document.documentElement.getAttribute("data-theme")).toBe("light");
    act(() => {
      screen.getByRole("button", { name: "Dark" }).click();
    });
    expect(document.documentElement.getAttribute("data-theme")).toBe("dark");
  });

  it("returns the default context outside a provider", () => {
    render(<Probe />);
    expect(screen.getByText("Theme: none")).toBeInTheDocument();
    expect(() => {
      screen.getByRole("button", { name: "Dark" }).click();
    }).not.toThrow();
  });
});
