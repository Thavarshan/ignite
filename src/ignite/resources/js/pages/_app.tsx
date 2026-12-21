import type { AppProps } from "@/lib/app";
import { AuthProvider } from "@/contexts/auth-context";
import { Toaster } from "@/components/ui/sonner";
import "../../css/globals.css";

/**
 * Root component for every page. Wraps pages in AuthProvider and adds the toast
 * container.
 */
export default function App({ Component, pageProps }: AppProps) {
  return (
    <AuthProvider>
      <Component {...pageProps} />
      <Toaster position="top-center" />
    </AuthProvider>
  );
}
