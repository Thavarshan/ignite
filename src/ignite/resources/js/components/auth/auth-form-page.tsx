import type { ReactNode, SubmitEvent } from "react";
import Head from "@/lib/head";
import Link from "@/lib/link";
import { Loader2 } from "lucide-react";
import { AuthShell } from "@/components/auth/auth-shell";
import { FormAlert } from "@/components/auth/form-alert";
import { PageLoader } from "@/components/auth/page-loader";
import { Button } from "@/components/ui/button";
import { withNextPath } from "@/lib/navigation";

interface AuthFormPageProps {
  checking: boolean;
  pageTitle: string;
  title: string;
  description: string;
  footerPrompt: string;
  footerLinkLabel: string;
  footerPath: string;
  nextPath: string | null;
  formError: string | null;
  submitting: boolean;
  submitLabel: string;
  pendingLabel: string;
  submitDisabled?: boolean;
  onSubmit: (event: SubmitEvent<HTMLFormElement>) => void;
  children: ReactNode;
}

/**
 * Sign-in or registration page frame. While checking is true it shows a loader.
 * Otherwise it sets the document title, shows the footer link to the other auth
 * page, and renders the form with its alert and submit button. The fields are
 * passed as children.
 */
export function AuthFormPage({
  checking,
  pageTitle,
  title,
  description,
  footerPrompt,
  footerLinkLabel,
  footerPath,
  nextPath,
  formError,
  submitting,
  submitLabel,
  pendingLabel,
  submitDisabled = false,
  onSubmit,
  children,
}: AuthFormPageProps) {
  if (checking) {
    return <PageLoader label="Checking your session..." />;
  }

  return (
    <>
      <Head>
        <title>{pageTitle}</title>
      </Head>
      <AuthShell
        title={title}
        description={description}
        footer={
          <>
            {footerPrompt}{" "}
            <Link
              href={withNextPath(footerPath, nextPath)}
              className="font-medium text-foreground underline underline-offset-4"
            >
              {footerLinkLabel}
            </Link>
          </>
        }
      >
        <form onSubmit={onSubmit} noValidate className="space-y-4">
          {formError ? <FormAlert message={formError} /> : null}
          {children}
          <Button
            type="submit"
            className="w-full"
            disabled={submitting || submitDisabled}
          >
            {submitting ? (
              <>
                <Loader2 className="animate-spin" />
                {pendingLabel}
              </>
            ) : (
              submitLabel
            )}
          </Button>
        </form>
      </AuthShell>
    </>
  );
}
