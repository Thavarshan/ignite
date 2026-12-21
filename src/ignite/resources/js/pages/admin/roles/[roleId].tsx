import Head from "@/lib/head";
import { useRouter } from "@/lib/router";
import { GrantSummary } from "@/components/admin/grant-summary";
import { PermissionGroupCard } from "@/components/admin/permission-group-card";
import { PageLoader } from "@/components/auth/page-loader";
import { ListSkeleton } from "@/components/common/list-skeleton";
import { ResourceView } from "@/components/common/resource-view";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/contexts/auth-context";
import { useRequireAuth } from "@/hooks/use-require-auth";
import { useRolePermissions } from "@/hooks/use-role-permissions";

/**
 * Admin page for choosing the permissions granted by one role. Permissions are
 * grouped by resource.
 */
export default function AdminRolePage() {
  const router = useRouter();
  const { status, token } = useRequireAuth();
  const { can } = useAuth();
  const roleId = Number(router.query.roleId);
  const allowed = can("roles:read") && can("permissions:read");
  const editor = useRolePermissions({ token, roleId, allowed });

  if (status !== "authenticated" || !token) {
    return <PageLoader label="Loading role..." />;
  }

  const roleName = editor.role.data?.name ?? "Role";

  return (
    <>
      <Head>
        <title>{`${roleName} · Ignite`}</title>
      </Head>
      <AppShell
        title={roleName}
        description={
          editor.role.data?.description ??
          "Choose the permissions this role grants."
        }
        breadcrumbs={[
          { label: "Roles", href: "/admin/roles" },
          { label: roleName },
        ]}
        actions={
          allowed && can("roles:update") ? (
            <Button
              size="sm"
              disabled={editor.saveDisabled}
              onClick={() => void editor.save()}
            >
              Save permissions
            </Button>
          ) : null
        }
      >
        <ResourceView
          allowed={allowed}
          error={editor.error}
          loading={editor.loading}
          loaded={editor.groups.length > 0}
          onRetry={editor.reloadAll}
          skeleton={
            <ListSkeleton
              rows={3}
              rowClassName="h-24 w-full rounded-xl"
              containerClassName="space-y-3"
            />
          }
        >
          <GrantSummary
            granted={editor.selected.size}
            total={editor.total}
            dirty={editor.dirty}
            onDiscard={editor.discard}
          />
          <div className="grid gap-4 md:grid-cols-2">
            {editor.groups.map(([resource, permissions]) => (
              <PermissionGroupCard
                key={resource}
                resource={resource}
                permissions={permissions}
                selected={editor.selected}
                canUpdate={can("roles:update")}
                onToggle={editor.toggle}
                onToggleAll={editor.toggleMany}
              />
            ))}
          </div>
        </ResourceView>
      </AppShell>
    </>
  );
}
