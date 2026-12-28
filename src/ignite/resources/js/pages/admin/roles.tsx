import Head from "@/lib/head";
import { Plus } from "lucide-react";
import { toast } from "sonner";
import { RoleDialog } from "@/components/admin/role-dialog";
import { RolesTable } from "@/components/admin/roles-table";
import { PageLoader } from "@/components/auth/page-loader";
import { ListSkeleton } from "@/components/common/list-skeleton";
import { ResourceView } from "@/components/common/resource-view";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/contexts/auth-context";
import { useApiResource } from "@/hooks/use-api-resource";
import { useRequireAuth } from "@/hooks/use-require-auth";
import { rolesApi } from "@/lib/api";
import { errorMessage } from "@/lib/errors";

/**
 * Admin page listing roles, with create, edit, and delete actions.
 */
export default function AdminRolesPage() {
  const { status, token } = useRequireAuth();
  const { can } = useAuth();
  const allowed = can("roles:read");
  const roles = useApiResource(token && allowed ? `roles:${token}` : null, () =>
    rolesApi.list(token ?? "", { limit: 100 }),
  );

  if (status !== "authenticated" || !token) {
    return <PageLoader label="Loading roles..." />;
  }

  async function handleDelete(roleId: number) {
    try {
      await rolesApi.remove(token ?? "", roleId);
      toast.success("Role deleted");
      roles.reload();
    } catch (error) {
      toast.error(errorMessage(error));
    }
  }

  return (
    <>
      <Head>
        <title>Roles · Ignite</title>
      </Head>
      <AppShell
        title="Roles"
        description="Bundles of permissions. Open a role to choose what it grants."
        actions={
          can("roles:create") ? (
            <RoleDialog
              token={token}
              onSaved={() => {
                roles.reload();
              }}
              trigger={
                <Button size="sm">
                  <Plus />
                  New role
                </Button>
              }
            />
          ) : null
        }
      >
        <ResourceView
          allowed={allowed}
          error={roles.error}
          loading={roles.loading}
          loaded={Boolean(roles.data)}
          onRetry={roles.reload}
          skeleton={<ListSkeleton rows={3} rowClassName="h-12 w-full" />}
        >
          <RolesTable
            roles={roles.data?.data ?? []}
            token={token}
            canUpdate={can("roles:update")}
            canReadPermissions={can("roles:read") && can("permissions:read")}
            canDelete={can("roles:delete")}
            onDelete={handleDelete}
            onSaved={() => {
              roles.reload();
            }}
          />
        </ResourceView>
      </AppShell>
    </>
  );
}
