import { useState, type SubmitEvent } from "react";
import { KeyRound, Loader2 } from "lucide-react";
import { FormAlert } from "@/components/auth/form-alert";
import { FormField } from "@/components/auth/form-field";
import { Button } from "@/components/ui/button";
import { SettingsCard } from "@/components/account/settings-card";
import { useAuth } from "@/contexts/auth-context";
import { useFormSubmission } from "@/hooks/use-form-submission";
import {
  collectErrors,
  validateConfirmation,
  validatePassword,
} from "@/lib/validation";

/**
 * Card with the form for changing the signed-in user's password. Changing the
 * password signs out the other sessions.
 */
export function PasswordCard() {
  const { updateProfile } = useAuth();

  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [passwordSuccess, setPasswordSuccess] = useState<string | null>(null);
  const {
    fieldErrors: passwordErrors,
    formError: passwordError,
    submitting: savingPassword,
    submit,
  } = useFormSubmission();

  async function handlePasswordSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();

    setPasswordSuccess(null);
    await submit(
      collectErrors({
        password: validatePassword(newPassword, {
          label: "New password",
          minLength: 8,
        }),
        confirmPassword: validateConfirmation(newPassword, confirmPassword, {
          missing: "Confirm your new password.",
          mismatch: "Passwords do not match.",
        }),
      }),
      async () => {
        await updateProfile({ password: newPassword });
        setNewPassword("");
        setConfirmPassword("");
        setPasswordSuccess(
          "Password updated. Other sessions have been signed out.",
        );
      },
      ["password"],
    );
  }

  return (
    <SettingsCard
      icon={<KeyRound className="size-4" />}
      title="Password"
      description="Changing your password revokes older tokens and keeps this session signed in."
    >
      <form
        onSubmit={(event) => void handlePasswordSubmit(event)}
        noValidate
        className="space-y-4"
      >
        {passwordError ? <FormAlert message={passwordError} /> : null}
        {passwordSuccess ? (
          <FormAlert kind="success" message={passwordSuccess} />
        ) : null}
        <div className="grid gap-4 sm:grid-cols-2">
          <FormField
            id="new-password"
            name="new-password"
            label="New password"
            type="password"
            autoComplete="new-password"
            hint="Use at least 8 characters."
            meter
            value={newPassword}
            onChange={(event) => {
              setNewPassword(event.target.value);
            }}
            error={passwordErrors.password}
            disabled={savingPassword}
          />
          <FormField
            id="confirm-new-password"
            name="confirm-new-password"
            label="Confirm new password"
            type="password"
            autoComplete="new-password"
            value={confirmPassword}
            onChange={(event) => {
              setConfirmPassword(event.target.value);
            }}
            error={passwordErrors.confirmPassword}
            disabled={savingPassword}
          />
        </div>
        <Button type="submit" disabled={savingPassword}>
          {savingPassword ? <Loader2 className="animate-spin" /> : <KeyRound />}
          {savingPassword ? "Updating..." : "Update password"}
        </Button>
      </form>
    </SettingsCard>
  );
}
