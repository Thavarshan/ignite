import { Copy, RefreshCw } from "lucide-react";
import { toast } from "sonner";
import { PasswordStrengthMeter } from "@/components/auth/password-strength";
import { Hint } from "@/components/common/hint";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { generatePassword } from "@/lib/password";

interface PasswordGeneratorProps {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  error?: string;
  disabled?: boolean;
}

/**
 * Password field with a generator. Generate fills the field with a random
 * password, and Copy puts it on the clipboard so it can be saved elsewhere.
 */
export function PasswordGenerator({
  id,
  label,
  value,
  onChange,
  error,
  disabled,
}: PasswordGeneratorProps) {
  const errorId = `${id}-error`;

  function copy() {
    navigator.clipboard.writeText(value).then(
      () => {
        toast.success("Password copied");
      },
      () => {
        toast.error("The password could not be copied.");
      },
    );
  }

  return (
    <div className="space-y-2">
      <Label htmlFor={id}>{label}</Label>
      <div className="flex gap-2">
        <Input
          id={id}
          name={id}
          type="text"
          autoComplete="new-password"
          spellCheck={false}
          value={value}
          disabled={disabled}
          aria-invalid={error ? true : undefined}
          aria-describedby={error ? errorId : undefined}
          onChange={(event) => {
            onChange(event.target.value);
          }}
        />
        <Hint label="Generate a new password">
          <Button
            type="button"
            variant="outline"
            size="icon"
            aria-label="Generate password"
            disabled={disabled}
            onClick={() => {
              onChange(generatePassword());
            }}
          >
            <RefreshCw />
          </Button>
        </Hint>
        <Hint label="Copy to the clipboard">
          <Button
            type="button"
            variant="outline"
            size="icon"
            aria-label="Copy password"
            disabled={disabled === true || !value}
            onClick={copy}
          >
            <Copy />
          </Button>
        </Hint>
      </div>
      <PasswordStrengthMeter password={value} />
      {error ? (
        <p id={errorId} className="text-xs text-destructive">
          {error}
        </p>
      ) : null}
    </div>
  );
}
