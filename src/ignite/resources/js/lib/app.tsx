import type { RoutePage } from "@/lib/routes";

/**
 * Props passed to the root page component by the Vite entry point.
 */
export interface AppProps {
  Component: RoutePage;
  pageProps: Record<string, never>;
}
