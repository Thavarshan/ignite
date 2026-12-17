import { apiRequest, withQuery } from "./client";
import type { Collection, Page, Permission, Role } from "./types";

interface RoleInput {
  name: string;
  description?: string | null;
}

export const rolesApi = {
  list(token: string, page: Page = {}): Promise<Collection<Role>> {
    return apiRequest<Collection<Role>>(withQuery("/v1/roles", page), {
      token,
    });
  },

  get(token: string, roleId: number): Promise<Role> {
    return apiRequest<Role>(`/v1/roles/${roleId}`, { token });
  },

  create(token: string, input: RoleInput): Promise<Role> {
    return apiRequest<Role>("/v1/roles", {
      method: "POST",
      token,
      body: input,
    });
  },

  update(
    token: string,
    roleId: number,
    input: Partial<RoleInput>,
  ): Promise<Role> {
    return apiRequest<Role>(`/v1/roles/${roleId}`, {
      method: "PUT",
      token,
      body: input,
    });
  },

  remove(token: string, roleId: number): Promise<void> {
    return apiRequest<undefined>(`/v1/roles/${roleId}`, {
      method: "DELETE",
      token,
    });
  },

  permissions(token: string, roleId: number): Promise<Collection<Permission>> {
    return apiRequest<Collection<Permission>>(
      `/v1/roles/${roleId}/permissions`,
      {
        token,
      },
    );
  },

  syncPermissions(
    token: string,
    roleId: number,
    permissionIds: number[],
  ): Promise<Collection<Permission>> {
    return apiRequest<Collection<Permission>>(
      `/v1/roles/${roleId}/permissions`,
      {
        method: "PUT",
        token,
        body: { permission_ids: permissionIds },
      },
    );
  },
};
