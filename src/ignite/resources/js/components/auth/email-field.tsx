import { FormField } from "@/components/auth/form-field";

interface EmailFieldProps {
  value: string;
  onChange: (value: string) => void;
  error?: string;
  disabled: boolean;
}

/**
 * Email input used by the sign-in and registration forms.
 */
export function EmailField({
  value,
  onChange,
  error,
  disabled,
}: EmailFieldProps) {
  return (
    <FormField
      id="email"
      name="email"
      label="Email"
      type="email"
      autoComplete="email"
      placeholder="you@example.com"
      value={value}
      onChange={(event) => {
        onChange(event.target.value);
      }}
      error={error}
      disabled={disabled}
    />
  );
}
