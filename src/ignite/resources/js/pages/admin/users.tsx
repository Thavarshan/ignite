import Head from "@/lib/head";
import { Plus } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { UserCreateDialog } from "@/components/admin/user-create-dialog";
import { UsersSummary } from "@/components/admin/users-summary";
import { UsersTable } from "@/components/admin/users-table";
import { PageLoader } from "@/components/auth/page-loader";
import { ListSkeleton } from "@/components/common/list-skeleton";
import { PagedSection } from "@/components/common/paged-section";
import { PAGE_SIZE } from "@/components/common/page-size";
import { ResourceView } from "@/components/common/resource-view";
import { AppShell } from "@/components/layout/app-shell";
import { useAuth } from "@/contexts/auth-context";
import { useApiResource } from "@/hooks/use-api-resource";
import { useRequireAuth } from "@/hooks/use-require-auth";
import { usersApi, type User } from "@/lib/api";
import { errorMessage } from "@/lib/errors";
import { matchesQuery, normalizeQuery } from "@/lib/search";

/**
 * Admin page listing users with paging. Each row can edit the user's details,
 * change their roles, or delete the account.
 */
export default function AdminUsersPage() {
  const { status, token } = useRequireAuth();

  if (status !== "authenticated" || !token) {
    return <PageLoader label="Loading users..." />;
  }

  return <UsersContent token={token} />;
}

function UsersContent({ token }: { token: string }) {
  const { can } = useAuth();
  const [offset, setOffset] = useState(0);
  const [query, setQuery] = useState("");
  const allowed = can("users:read");
  const users = useApiResource(
    allowed ? `admin-users:${token}:${offset}` : null,
    () => usersApi.list(token, { limit: PAGE_SIZE, offset }),
  );

  const all = users.data?.data ?? [];
  const needle = normalizeQuery(query);
  const rows = all.filter((user) =>
    matchesQuery(needle, user.name, user.username, user.email),
  );

  async function handleResendInvitation(user: User) {
    try {
      await usersApi.resendInvitation(token, user.username);
      toast.success(`Invitation sent to ${user.email}`);
    } catch (error) {
      toast.error(errorMessage(error));
    }
  }

  async function handleDelete(username: string) {
    try {
      await usersApi.remove(token, username);
      toast.success(`Deleted ${username}`);
      users.reload();
    } catch (error) {
      toast.error(errorMessage(error));
    }
  }

  return (
    <>
      <Head>
        <title>Users · Ignite</title>
      </Head>
      <AppShell
        title="Users"
        description="Everyone with an account, and the roles that grant them access."
        actions={
          can("users:create") ? (
            <UserCreateDialog
              token={token}
              onSaved={() => {
                users.reload();
              }}
              trigger={
                <Button size="sm">
                  <Plus />
                  New user
                </Button>
              }
            />
          ) : null
        }
      >
        <ResourceView
          allowed={allowed}
          error={users.error}
          loading={users.loading}
          loaded={Boolean(users.data)}
          onRetry={users.reload}
          skeleton={<ListSkeleton rows={4} rowClassName="h-12 w-full" />}
        >
          <UsersSummary users={all} />
          <PagedSection
            offset={offset}
            count={all.length}
            onOffsetChange={setOffset}
            subject="users"
            query={query}
            onQueryChange={setQuery}
            empty={rows.length === 0 && all.length > 0}
          >
            {rows.length > 0 ? (
              <UsersTable
                users={rows}
                token={token}
                canUpdate={can("users:update")}
                canDelete={can("users:delete")}
                canInvite={can("users:create")}
                canManageRoles={can("roles:update") && can("roles:read")}
                onResendInvitation={handleResendInvitation}
                onDelete={handleDelete}
                onSaved={users.reload}
              />
            ) : null}
          </PagedSection>
        </ResourceView>
      </AppShell>
    </>
  );
}
