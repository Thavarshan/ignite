import { Loader2 } from "lucide-react";

interface PageLoaderProps {
  label?: string;
}

/**
 * Full-page loading state with a spinner and a status message. The message is
 * announced to screen readers.
 */
export function PageLoader({ label = "Loading..." }: PageLoaderProps) {
  return (
    <main
      role="status"
      aria-live="polite"
      className="flex min-h-screen flex-col items-center justify-center gap-3 bg-muted/30 px-4 text-sm text-muted-foreground"
    >
      <Loader2 className="size-5 animate-spin" />
      <span>{label}</span>
    </main>
  );
}
