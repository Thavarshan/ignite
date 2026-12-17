import { useMemo, useState } from "react";
import { toast } from "sonner";
import { useApiResource, type ApiResource } from "@/hooks/use-api-resource";
import {
  permissionsApi,
  rolesApi,
  type Permission,
  type Role,
} from "@/lib/api";
import { errorMessage } from "@/lib/errors";

type PermissionGroup = [string, Permission[]];

export interface RolePermissionsState {
  role: ApiResource<Role>;
  groups: PermissionGroup[];
  selected: Set<number>;
  saveDisabled: boolean;
  loading: boolean;
  error: unknown;
  reloadAll: () => void;
  toggle: (permissionId: number, checked: boolean) => void;
  save: () => Promise<void>;
}

interface RolePermissionsOptions {
  token: string | null;
  roleId: number;
  allowed: boolean;
}

function isRoleId(value: number): boolean {
  return Number.isInteger(value) && value > 0;
}

function groupByResource(permissions: Permission[]): PermissionGroup[] {
  const groups = new Map<string, Permission[]>();
  for (const permission of permissions) {
    const group = groups.get(permission.resource) ?? [];
    group.push(permission);
    groups.set(permission.resource, group);
  }
  return [...groups.entries()].sort(([left], [right]) =>
    left.localeCompare(right),
  );
}

/**
 * Loads a role, the full permission catalog, and the permissions the role
 * grants. Changes to the grant set are kept as a draft until save writes them
 * to the API.
 */
export function useRolePermissions({
  token,
  roleId,
  allowed,
}: RolePermissionsOptions): RolePermissionsState {
  const enabled = Boolean(token && isRoleId(roleId) && allowed);
  const keyFor = (name: string) =>
    enabled ? `${name}:${token}:${roleId}` : null;

  const role = useApiResource(keyFor("role"), () =>
    rolesApi.get(token ?? "", roleId),
  );
  const catalog = useApiResource(enabled ? `permissions:${token}` : null, () =>
    permissionsApi.list(token ?? "", { limit: 100 }),
  );
  const granted = useApiResource(keyFor("role-permissions"), () =>
    rolesApi.permissions(token ?? "", roleId),
  );

  const grantedIds = useMemo(
    () =>
      new Set((granted.data?.data ?? []).map((permission) => permission.id)),
    [granted.data],
  );
  const [draft, setDraft] = useState<Set<number> | null>(null);
  const [saving, setSaving] = useState(false);
  const selected = draft ?? grantedIds;

  function toggle(permissionId: number, checked: boolean) {
    setDraft((current) => {
      const next = new Set(current ?? grantedIds);
      if (checked) {
        next.add(permissionId);
      } else {
        next.delete(permissionId);
      }
      return next;
    });
  }

  async function save() {
    setSaving(true);
    try {
      await rolesApi.syncPermissions(token ?? "", roleId, [...selected]);
      toast.success("Permissions saved");
      setDraft(null);
      granted.reload();
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setSaving(false);
    }
  }

  function reloadAll() {
    role.reload();
    catalog.reload();
    granted.reload();
  }

  return {
    role,
    groups: groupByResource(catalog.data?.data ?? []),
    selected,
    saveDisabled: draft === null || saving,
    loading: [role, catalog, granted].some((resource) => resource.loading),
    error: role.error ?? catalog.error ?? granted.error,
    reloadAll,
    toggle,
    save,
  };
}
