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
  dirty: boolean;
  total: number;
  loading: boolean;
  error: unknown;
  reloadAll: () => void;
  toggle: (permissionId: number, checked: boolean) => void;
  toggleMany: (permissionIds: number[], checked: boolean) => void;
  discard: () => void;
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

function isEnabled(
  token: string | null,
  roleId: number,
  allowed: boolean,
): boolean {
  return Boolean(token) && isRoleId(roleId) && allowed;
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

function withChange(
  base: Set<number>,
  permissionIds: number[],
  checked: boolean,
): Set<number> {
  const next = new Set(base);
  for (const id of permissionIds) {
    if (checked) {
      next.add(id);
    } else {
      next.delete(id);
    }
  }
  return next;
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
  const enabled = isEnabled(token, roleId, allowed);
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

  function toggleMany(permissionIds: number[], checked: boolean) {
    setDraft((current) =>
      withChange(current ?? grantedIds, permissionIds, checked),
    );
  }

  function toggle(permissionId: number, checked: boolean) {
    toggleMany([permissionId], checked);
  }

  function discard() {
    setDraft(null);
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
    dirty: draft !== null,
    total: catalog.data?.data.length ?? 0,
    loading: [role, catalog, granted].some((resource) => resource.loading),
    error: [role, catalog, granted].find((resource) => resource.error)?.error,
    reloadAll,
    toggle,
    toggleMany,
    discard,
    save,
  };
}
