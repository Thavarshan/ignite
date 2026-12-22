import { useState, type SubmitEvent } from "react";
import { AuthFormPage } from "@/components/auth/auth-form-page";
import { FormField } from "@/components/auth/form-field";
import { useFormSubmission } from "@/hooks/use-form-submission";
import { authApi } from "@/lib/api";
import Link from "@/lib/link";
import { useRouter } from "@/lib/router";
import {
  collectErrors,
  validateConfirmation,
  validatePassword,
} from "@/lib/validation";
import { toast } from "sonner";

/**
 * Set a new password using the single-use token from a reset email.
 */
export default function ResetPasswordPage() {
  const router = useRouter();
  const token =
    typeof router.query.token === "string" ? router.query.token : "";
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const { fieldErrors, formError, submitting, submit } = useFormSubmission();

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!token) {
      return;
    }
    await submit(
      collectErrors({
        password: validatePassword(password, {
          label: "Password",
          minLength: 8,
        }),
        confirmation: validateConfirmation(password, confirmation, {
          missing: "Confirm your password.",
          mismatch: "Passwords do not match.",
        }),
      }),
      async () => {
        await authApi.resetPassword({ token, password });
        toast.success(
          "Your password has been reset. Sign in with your new password.",
        );
        await router.replace("/login");
      },
      ["password", "confirmation"],
    );
  }

  const linkError = token
    ? null
    : "This password reset link is invalid or has expired.";

  return (
    <AuthFormPage
      checking={false}
      pageTitle="Reset password · Ignite"
      title="Choose a new password"
      description="Enter and confirm the new password for your account."
      footerPrompt="Need a new reset link?"
      footerLinkLabel="Request one"
      footerPath="/forgot-password"
      nextPath={null}
      formError={formError ?? linkError}
      submitting={submitting}
      submitDisabled={!token}
      submitLabel="Reset password"
      pendingLabel="Resetting..."
      onSubmit={(event) => void handleSubmit(event)}
    >
      <FormField
        id="password"
        name="password"
        label="New password"
        type="password"
        autoComplete="new-password"
        hint="Use at least 8 characters."
        meter
        value={password}
        onChange={(event) => {
          setPassword(event.target.value);
        }}
        error={fieldErrors.password}
        disabled={submitting || !token}
      />
      <FormField
        id="confirm-password"
        name="confirmation"
        label="Confirm new password"
        type="password"
        autoComplete="new-password"
        value={confirmation}
        onChange={(event) => {
          setConfirmation(event.target.value);
        }}
        error={fieldErrors.confirmation}
        disabled={submitting || !token}
      />
      {!token ? (
        <p className="text-sm">
          <Link
            href="/forgot-password"
            className="underline underline-offset-4"
          >
            Request a new reset link
          </Link>
        </p>
      ) : null}
    </AuthFormPage>
  );
}
