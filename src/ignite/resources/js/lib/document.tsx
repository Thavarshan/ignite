import type { ReactNode } from "react";

/**
 * Root HTML element for the static document shell.
 */
export function Html({
  lang,
  children,
}: {
  lang: string;
  children: ReactNode;
}) {
  return <html lang={lang}>{children}</html>;
}

/**
 * Head element for the Vite document shell.
 */
export function Head() {
  return (
    <head>
      <meta charSet="utf-8" />
      <meta name="viewport" content="width=device-width, initial-scale=1" />
      <title>Ignite</title>
    </head>
  );
}

/**
 * Application mount point filled by the Vite client bundle.
 */
export function Main() {
  return <div id="root" />;
}

/**
 * Module script that boots the Vite client.
 */
export function NextScript() {
  return <script type="module" src="/main.tsx" />;
}
