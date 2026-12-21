import { useRouter } from "@/lib/router";
import { useState, type SubmitEvent } from "react";
import { toast } from "sonner";
import { AuthFormPage } from "@/components/auth/auth-form-page";
import { PasswordGenerator } from "@/components/auth/password-generator";
import { useFormSubmission } from "@/hooks/use-form-submission";
import { authApi } from "@/lib/api";
import { generatePassword } from "@/lib/password";
import { collectErrors, validatePassword } from "@/lib/validation";

/**
 * Page an invited user opens from the invitation email. The link carries a
 * single-use token; the user chooses a password, starting from a generated one.
 */
export default function SetPasswordPage() {
  const router = useRouter();
  const token =
    typeof router.query.token === "string" ? router.query.token : "";
  const [password, setPassword] = useState(() => generatePassword());
  const { fieldErrors, formError, submitting, submit } = useFormSubmission();

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();

    await submit(
      collectErrors({
        password: validatePassword(password, {
          label: "Password",
          minLength: 8,
        }),
      }),
      async () => {
        await authApi.setPassword({ token, password });
        toast.success("Password set. Sign in with your new password.");
        await router.push("/login");
      },
      ["password"],
    );
  }

  return (
    <AuthFormPage
      checking={false}
      pageTitle="Set your password · Ignite"
      title="Set your password"
      description="Choose a password to finish setting up your Ignite account."
      footerPrompt="Already set your password?"
      footerLinkLabel="Sign in"
      footerPath="/login"
      nextPath={null}
      formError={formError}
      submitting={submitting}
      submitLabel="Set password"
      pendingLabel="Saving..."
      onSubmit={(event) => void handleSubmit(event)}
    >
      <PasswordGenerator
        id="password"
        label="Password"
        value={password}
        onChange={setPassword}
        error={fieldErrors.password}
        disabled={submitting}
      />
    </AuthFormPage>
  );
}
