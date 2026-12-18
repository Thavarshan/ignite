import { useState, type SubmitEvent } from "react";
import { AuthFormPage } from "@/components/auth/auth-form-page";
import { EmailField } from "@/components/auth/email-field";
import { FormField } from "@/components/auth/form-field";
import { useAuth } from "@/contexts/auth-context";
import { useAuthPage } from "@/hooks/use-auth-page";
import { useFormSubmission } from "@/hooks/use-form-submission";
import {
  collectErrors,
  validateConfirmation,
  validateEmail,
  validateName,
  validatePassword,
} from "@/lib/validation";

/**
 * Registration page. Validates the form, creates the account, and signs the
 * user in.
 */
export default function RegisterPage() {
  const { register } = useAuth();
  const { nextPath, checking } = useAuthPage();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const { fieldErrors, formError, submitting, submit } = useFormSubmission();

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();

    const trimmedName = name.trim();
    const trimmedEmail = email.trim();
    await submit(
      collectErrors({
        name: validateName(trimmedName),
        email: validateEmail(trimmedEmail),
        password: validatePassword(password, {
          label: "Password",
          minLength: 8,
        }),
        confirmPassword: validateConfirmation(password, confirmPassword, {
          missing: "Confirm your password.",
          mismatch: "Passwords do not match.",
        }),
      }),
      () =>
        register({
          name: trimmedName,
          email: trimmedEmail,
          password,
        }),
      ["name", "email", "password"],
    );
  }

  return (
    <AuthFormPage
      checking={checking}
      pageTitle="Create account · Ignite"
      title="Create your account"
      description="Start using Ignite in a few seconds."
      footerPrompt="Already have an account?"
      footerLinkLabel="Sign in"
      footerPath="/login"
      nextPath={nextPath}
      formError={formError}
      submitting={submitting}
      submitLabel="Create account"
      pendingLabel="Creating account..."
      onSubmit={(event) => void handleSubmit(event)}
    >
      <FormField
        id="name"
        name="name"
        label="Name"
        autoComplete="name"
        placeholder="Ada Lovelace"
        value={name}
        onChange={(event) => {
          setName(event.target.value);
        }}
        error={fieldErrors.name}
        disabled={submitting}
      />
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
        autoComplete="new-password"
        hint="Use at least 8 characters."
        meter
        value={password}
        onChange={(event) => {
          setPassword(event.target.value);
        }}
        error={fieldErrors.password}
        disabled={submitting}
      />
      <FormField
        id="confirm-password"
        name="confirm-password"
        label="Confirm password"
        type="password"
        autoComplete="new-password"
        value={confirmPassword}
        onChange={(event) => {
          setConfirmPassword(event.target.value);
        }}
        error={fieldErrors.confirmPassword}
        disabled={submitting}
      />
    </AuthFormPage>
  );
}
