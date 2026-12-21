import type { ComponentType } from "react";

/**
 * Props passed to the root page component by the Vite entry point.
 */
export interface AppProps {
  Component: ComponentType<Record<string, never>>;
  pageProps: Record<string, never>;
}
