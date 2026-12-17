import { Head, Html, Main, NextScript } from "next/document";

/**
 * Custom HTML document. Sets the page language and places the Next.js scripts.
 */
export default function Document() {
  return (
    <Html lang="en">
      <Head />
      <body>
        <Main />
        <NextScript />
      </body>
    </Html>
  );
}
