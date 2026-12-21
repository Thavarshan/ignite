import Head from "@/lib/head";
import { AccountSummary } from "@/components/account/account-summary";
import { DeleteAccountCard } from "@/components/account/delete-account-card";
import { PasswordCard } from "@/components/account/password-card";
import { ProfileCard } from "@/components/account/profile-card";
import { PageLoader } from "@/components/auth/page-loader";
import { AppShell } from "@/components/layout/app-shell";
import { useRequireAuth } from "@/hooks/use-require-auth";

/**
 * Account settings page. Waits for the session to load, then shows the profile,
 * password, and delete account forms.
 */
export default function AccountPage() {
  const { status, user } = useRequireAuth();

  if (status !== "authenticated" || !user) {
    return <PageLoader label="Loading account..." />;
  }

  return (
    <>
      <Head>
        <title>Account · Ignite</title>
      </Head>
      <AppShell
        title="Account"
        description="Manage your profile, password, and account."
      >
        <div className="grid gap-6">
          <AccountSummary user={user} />
          <ProfileCard user={user} />
          <PasswordCard />
          <DeleteAccountCard />
        </div>
      </AppShell>
    </>
  );
}
