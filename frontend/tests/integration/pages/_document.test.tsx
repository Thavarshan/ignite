import type { ReactNode } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";
import Document from "@/pages/_document";

vi.mock("next/document", () => ({
  Html: ({ lang, children }: { lang: string; children: ReactNode }) => (
    <html lang={lang}>{children}</html>
  ),
  Head: () => <div id="__head" />,
  Main: () => <div id="__next" />,
  NextScript: () => <script id="__next_script" />,
}));

describe("Document", () => {
  it("sets the page language to English and places the app and scripts", () => {
    const markup = renderToStaticMarkup(<Document />);

    expect(markup).toContain('<html lang="en">');
    expect(markup).toContain('<div id="__head"></div>');
    expect(markup).toContain('<div id="__next"></div>');
    expect(markup).toContain('<script id="__next_script"></script>');
    expect(markup).toContain("<body>");
  });
});
