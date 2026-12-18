import { KeyRound, Layers } from "lucide-react";
import { StatCard } from "@/components/common/stat-card";
import type { Permission } from "@/lib/api";

/**
 * Two cards above the permissions table: how many permissions are on the page
 * and which resources they cover.
 */
export function PermissionsSummary({
  permissions,
}: {
  permissions: Permission[];
}) {
  const resources = [
    ...new Set(permissions.map((permission) => permission.resource)),
  ].sort();

  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <StatCard
        icon={<KeyRound />}
        label="Permissions on this page"
        value={permissions.length}
      />
      <StatCard
        icon={<Layers />}
        label="Resources covered"
        value={resources.length}
        detail={resources.join(", ")}
      />
    </div>
  );
}
