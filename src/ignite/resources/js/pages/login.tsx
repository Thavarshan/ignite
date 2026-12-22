import { useState, type SubmitEvent } from "react";
import { AuthFormPage } from "@/components/auth/auth-form-page";
import { EmailField } from "@/components/auth/email-field";
import { FormField } from "@/components/auth/form-field";
import Link from "@/lib/link";
import { useAuth } from "@/contexts/auth-context";
import { useAuthPage } from "@/hooks/use-auth-page";
import { useFormSubmission } from "@/hooks/use-form-submission";
import {
  collectErrors,
  validateEmail,
  validatePassword,
} from "@/lib/validation";

/**
 * Sign-in page. Validates the form, signs the user in, and sends them to the
 * next page in the query string or to the dashboard.
 */
export default function LoginPage() {
  const { login } = useAuth();
  const { nextPath, checking } = useAuthPage();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const { fieldErrors, formError, submitting, submit } = useFormSubmission();

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();

    const trimmedEmail = email.trim();
    await submit(
      collectErrors({
        email: validateEmail(trimmedEmail),
        password: validatePassword(password, {
          label: "Password",
          minLength: 1,
        }),
      }),
      () => login({ email: trimmedEmail, password }),
      ["email", "password"],
    );
  }

  return (
    <AuthFormPage
      checking={checking}
      pageTitle="Sign in · Ignite"
      title="Welcome back"
      description="Sign in to continue to your Ignite account."
      footerPrompt="Don't have an account?"
      footerLinkLabel="Create one"
      footerPath="/register"
      nextPath={nextPath}
      formError={formError}
      submitting={submitting}
      submitLabel="Sign in"
      pendingLabel="Signing in..."
      onSubmit={(event) => void handleSubmit(event)}
    >
      <EmailField
        value={email}
        onChange={setEmail}
        error={fieldErrors.email}
        disabled={submitting}
      />
      <FormField
        id="password"
        name="password"
        label="Password"
        type="password"
        autoComplete="current-password"
        value={password}
        onChange={(event) => {
          setPassword(event.target.value);
        }}
        error={fieldErrors.password}
        disabled={submitting}
      />
      <div className="-mt-2 text-right text-sm">
        <Link
          href="/forgot-password"
          className="font-medium text-foreground underline underline-offset-4"
        >
          Forgot password?
        </Link>
      </div>
    </AuthFormPage>
  );
}
