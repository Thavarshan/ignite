import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it } from "vitest";
import Document from "@/pages/_document";
import { Head, Html, Main, NextScript } from "@/lib/document";

describe("Document", () => {
  it("sets the page language and mounts the SPA shell", () => {
    const markup = renderToStaticMarkup(<Document />);

    expect(markup).toContain('<html lang="en">');
    expect(markup).toContain('<meta name="viewport"');
    expect(markup).toContain("<title>Ignite</title>");
    expect(markup).toContain('<div id="root"></div>');
    expect(markup).toContain('src="/main.tsx"');
    expect(markup).toContain("<body>");
  });

  it("renders document parts independently", () => {
    expect(renderToStaticMarkup(<Html lang="fr">Content</Html>)).toContain(
      '<html lang="fr">',
    );
    expect(renderToStaticMarkup(<Html lang="fr">Content</Html>)).toContain(
      "Content",
    );
    expect(renderToStaticMarkup(<Head />)).toContain("<title>Ignite</title>");
    expect(renderToStaticMarkup(<Main />)).toBe('<div id="root"></div>');
    expect(renderToStaticMarkup(<NextScript />)).toBe(
      '<script type="module" src="/main.tsx"></script>',
    );
  });
});
