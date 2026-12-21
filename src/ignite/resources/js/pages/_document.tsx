import { Head, Html, Main, NextScript } from "@/lib/document";

/**
 * Static HTML document shell. Sets the page language and mounts the Vite
 * application bundle.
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
