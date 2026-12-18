import Head from "next/head";
import { useState } from "react";
import { Plus } from "lucide-react";
import { toast } from "sonner";
import { PermissionDialog } from "@/components/admin/permission-dialog";
import { PermissionsTable } from "@/components/admin/permissions-table";
import { PageLoader } from "@/components/auth/page-loader";
import { ListSkeleton } from "@/components/common/list-skeleton";
import { PagedSection } from "@/components/common/paged-section";
import { PAGE_SIZE } from "@/components/common/page-size";
import { ResourceView } from "@/components/common/resource-view";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/contexts/auth-context";
import { useApiResource } from "@/hooks/use-api-resource";
import { useRequireAuth } from "@/hooks/use-require-auth";
import { permissionsApi } from "@/lib/api";
import { errorMessage } from "@/lib/errors";

/**
 * Admin page listing permissions, with paging, creating, and deleting.
 */
export default function AdminPermissionsPage() {
  const { status, token } = useRequireAuth();
  const { can } = useAuth();
  const [offset, setOffset] = useState(0);
  const allowed = can("permissions:read");
  const permissions = useApiResource(
    token && allowed ? `permissions:${token}:${offset}` : null,
    () => permissionsApi.list(token ?? "", { limit: PAGE_SIZE, offset }),
  );

  if (status !== "authenticated" || !token) {
    return <PageLoader label="Loading permissions..." />;
  }

  const rows = permissions.data?.data ?? [];

  async function handleDelete(permissionId: number) {
    try {
      await permissionsApi.remove(token ?? "", permissionId);
      toast.success("Permission deleted");
      permissions.reload();
    } catch (error) {
      toast.error(errorMessage(error));
    }
  }

  return (
    <>
      <Head>
        <title>Permissions · Ignite</title>
      </Head>
      <AppShell
        title="Permissions"
        description="The actions the API checks, named resource:action."
        actions={
          can("permissions:create") ? (
            <PermissionDialog
              token={token}
              onSaved={() => {
                permissions.reload();
              }}
              trigger={
                <Button size="sm">
                  <Plus />
                  New permission
                </Button>
              }
            />
          ) : null
        }
      >
        <ResourceView
          allowed={allowed}
          error={permissions.error}
          loading={permissions.loading}
          loaded={Boolean(permissions.data)}
          onRetry={permissions.reload}
          skeleton={<ListSkeleton rows={4} rowClassName="h-12 w-full" />}
        >
          <PagedSection
            offset={offset}
            count={rows.length}
            onOffsetChange={setOffset}
          >
            <PermissionsTable
              permissions={rows}
              token={token}
              canUpdate={can("permissions:update")}
              canDelete={can("permissions:delete")}
              onDelete={handleDelete}
              onSaved={() => {
                permissions.reload();
              }}
            />
          </PagedSection>
        </ResourceView>
      </AppShell>
    </>
  );
}
