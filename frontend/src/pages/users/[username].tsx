import Head from "next/head";
import { useRouter } from "next/router";
import { PageLoader } from "@/components/auth/page-loader";
import { ListSkeleton } from "@/components/common/list-skeleton";
import { ResourceView } from "@/components/common/resource-view";
import { UserAvatar } from "@/components/common/user-avatar";
import { AppShell } from "@/components/layout/app-shell";
import { Card, CardContent } from "@/components/ui/card";
import { useApiResource } from "@/hooks/use-api-resource";
import { useRequireAuth } from "@/hooks/use-require-auth";
import { usersApi } from "@/lib/api";
import { formatDateTime } from "@/lib/format";

/**
 * Public profile of one user, found by username. Shows the name, username,
 * and join date, and never the email address.
 */
export default function UserProfilePage() {
  const router = useRouter();
  const { status, token } = useRequireAuth();
  const username =
    typeof router.query.username === "string" ? router.query.username : "";
  const profile = useApiResource(
    token && username ? `user:${token}:${username}` : null,
    () => usersApi.get(token ?? "", username),
  );

  if (status !== "authenticated" || !token) {
    return <PageLoader label="Loading profile..." />;
  }

  const name = profile.data?.name ?? "Profile";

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
            <Card className="max-w-xl">
              <CardContent className="flex items-center gap-4 pt-6">
                <UserAvatar name={profile.data.name} className="size-14" />
                <div className="leading-tight">
                  <p className="font-medium">{profile.data.name}</p>
                  <p className="text-sm text-muted-foreground">
                    @{profile.data.username}
                  </p>
                  <p className="text-xs text-muted-foreground">
                    Joined {formatDateTime(profile.data.created_at)}
                  </p>
                </div>
              </CardContent>
            </Card>
          ) : null}
        </ResourceView>
      </AppShell>
    </>
  );
}
