import type { ComponentProps } from "react";
import { PasswordInput } from "@/components/auth/password-input";
import { PasswordStrengthMeter } from "@/components/auth/password-strength";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

interface FormFieldProps extends ComponentProps<typeof Input> {
  id: string;
  label: string;
  error?: string;
  hint?: string;
  meter?: boolean;
}

/**
 * Labelled input with an optional hint and an error message. The error is
 * linked to the input for screen readers, and the hint is hidden when there is
 * an error. A password field gets a show/hide button and a Caps Lock warning,
 * and a strength meter when meter is true.
 */
export function FormField({
  id,
  label,
  error,
  hint,
  meter = false,
  ...props
}: FormFieldProps) {
  const errorId = `${id}-error`;
  const hintId = `${id}-hint`;
  const shared = {
    id,
    "aria-invalid": error ? true : undefined,
    "aria-describedby": describedBy(
      hint ? hintId : null,
      error ? errorId : null,
    ),
  };
  const isPassword = props.type === "password";

  return (
    <div className="space-y-2">
      <Label htmlFor={id}>{label}</Label>
      {isPassword ? (
        <PasswordInput {...shared} {...props} />
      ) : (
        <Input {...shared} {...props} />
      )}
      {isPassword && meter ? (
        <PasswordStrengthMeter password={String(props.value ?? "")} />
      ) : null}
      <FieldMessages
        hint={error ? undefined : hint}
        hintId={hintId}
        error={error}
        errorId={errorId}
      />
    </div>
  );
}

function describedBy(...ids: (string | null)[]): string | undefined {
  return ids.filter(Boolean).join(" ") || undefined;
}

function FieldMessages({
  hint,
  hintId,
  error,
  errorId,
}: {
  hint?: string;
  hintId: string;
  error?: string;
  errorId: string;
}) {
  return (
    <>
      {hint ? (
        <p id={hintId} className="text-xs text-muted-foreground">
          {hint}
        </p>
      ) : null}
      {error ? (
        <p id={errorId} className="text-xs text-destructive">
          {error}
        </p>
      ) : null}
    </>
  );
}
