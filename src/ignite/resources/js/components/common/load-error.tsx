import { AlertCircle } from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { errorMessage } from "@/lib/errors";

interface LoadErrorProps {
  error: unknown;
  onRetry: () => void;
}

/**
 * Error banner showing the message for a failed request, with a button to try
 * again.
 */
export function LoadError({ error, onRetry }: LoadErrorProps) {
  return (
    <Alert variant="destructive">
      <AlertCircle />
      <AlertTitle>We could not load this</AlertTitle>
      <AlertDescription className="flex flex-wrap items-center gap-3">
        <span>{errorMessage(error)}</span>
        <Button type="button" size="sm" variant="outline" onClick={onRetry}>
          Try again
        </Button>
      </AlertDescription>
    </Alert>
  );
}
