import { useState, type SubmitEvent } from "react";
import { AuthFormPage } from "@/components/auth/auth-form-page";
import { EmailField } from "@/components/auth/email-field";
import { useAuthPage } from "@/hooks/use-auth-page";
import { useFormSubmission } from "@/hooks/use-form-submission";
import { authApi } from "@/lib/api";
import { collectErrors, validateEmail } from "@/lib/validation";

const GENERIC_SUCCESS =
  "If an account exists for that email, password reset instructions will be sent.";

/**
 * Request a password reset without revealing whether an account exists.
 */
export default function ForgotPasswordPage() {
  const { checking } = useAuthPage();
  const [email, setEmail] = useState("");
  const [requested, setRequested] = useState(false);
  const { fieldErrors, formError, submitting, submit } = useFormSubmission();

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    setRequested(false);
    const trimmedEmail = email.trim();
    await submit(
      collectErrors({ email: validateEmail(trimmedEmail) }),
      async () => {
        await authApi.requestPasswordReset({ email: trimmedEmail });
        setRequested(true);
      },
      ["email"],
    );
  }

  return (
    <AuthFormPage
      checking={checking}
      pageTitle="Forgot password · Ignite"
      title="Forgot your password?"
      description="Enter your email and we’ll send a reset link if an account exists."
      footerPrompt="Remembered your password?"
      footerLinkLabel="Sign in"
      footerPath="/login"
      nextPath={null}
      formError={formError}
      submitting={submitting}
      submitLabel="Send reset link"
      pendingLabel="Sending..."
      onSubmit={(event) => void handleSubmit(event)}
    >
      {requested ? (
        <p role="status" className="text-sm text-muted-foreground">
          {GENERIC_SUCCESS}
        </p>
      ) : null}
      <EmailField
        value={email}
        onChange={setEmail}
        error={fieldErrors.email}
        disabled={submitting}
      />
    </AuthFormPage>
  );
}
