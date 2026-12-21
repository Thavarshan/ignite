import { CheckCircle2, TriangleAlert } from "lucide-react";
import { Alert, AlertDescription } from "@/components/ui/alert";

interface FormAlertProps {
  kind?: "error" | "success";
  message: string;
}

/**
 * Inline alert for a form. Shows an error by default, or a success message when
 * kind is set to success.
 */
export function FormAlert({ kind = "error", message }: FormAlertProps) {
  const isError = kind === "error";

  return (
    <Alert variant={isError ? "destructive" : "default"}>
      {isError ? <TriangleAlert /> : <CheckCircle2 />}
      <AlertDescription>{message}</AlertDescription>
    </Alert>
  );
}
