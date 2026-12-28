import Head from "@/lib/head";
import { useRouter } from "@/lib/router";
import { PageLoader } from "@/components/auth/page-loader";
import { ListSkeleton } from "@/components/common/list-skeleton";
import { ProfileSummary } from "@/components/common/profile-summary";
import { ResourceView } from "@/components/common/resource-view";
import { AppShell } from "@/components/layout/app-shell";
import { UserActivityTimeline } from "@/components/common/user-activity-timeline";
import { useAuth } from "@/contexts/auth-context";
import { useApiResource } from "@/hooks/use-api-resource";
import { useRequireAuth } from "@/hooks/use-require-auth";
import { usersApi, type User } from "@/lib/api";

/**
 * Public profile of one user, found by username. Shows the name, username,
 * and join date, and never the email address.
 */
export default function UserProfilePage() {
  const router = useRouter();
  const { status, token, user } = useRequireAuth();
  const username =
    typeof router.query.username === "string" ? router.query.username : "";

  if (status !== "authenticated" || !token) {
    return <PageLoader label="Loading profile..." />;
  }

  return <ProfileContent token={token} username={username} viewer={user} />;
}

function ProfileContent({
  token,
  username,
  viewer,
}: {
  token: string;
  username: string;
  viewer: User | null;
}) {
  const { can, isAdmin } = useAuth();
  const profile = useApiResource(
    username ? `user:${token}:${username}` : null,
    () => usersApi.get(token, username),
  );

  const name = profile.data?.name ?? "Profile";
  const isSelf = viewer?.username === profile.data?.username;

  return (
    <>
      <Head>
        <title>{`${name} · Ignite`}</title>
      </Head>
      <AppShell
        title={name}
        description={profile.data ? `@${profile.data.username}` : undefined}
        breadcrumbs={[{ label: "Profile" }]}
      >
        <ResourceView
          allowed
          error={profile.error}
          loading={profile.loading}
          loaded={Boolean(profile.data)}
          onRetry={profile.reload}
          skeleton={<ListSkeleton rows={1} rowClassName="h-24 w-full" />}
        >
          {profile.data ? (
            <div className="space-y-6">
              <ProfileSummary profile={profile.data} isSelf={isSelf} />
              {canViewProfileActivity(can, isAdmin, isSelf) ? (
                <UserActivityTimeline
                  token={token}
                  username={profile.data.username}
                  isSelf={isSelf}
                  profileName={profile.data.name}
                />
              ) : null}
            </div>
          ) : null}
        </ResourceView>
      </AppShell>
    </>
  );
}

function canViewProfileActivity(
  can: (permission: string) => boolean,
  isAdmin: boolean,
  isSelf: boolean,
): boolean {
  return isAdmin || (isSelf && can("users:read"));
}
