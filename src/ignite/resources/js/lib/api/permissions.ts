import { apiRequest, withQuery } from "./client";
import type { Collection, Page, Permission, PermissionOptions } from "./types";

interface PermissionInput {
  name: string;
  description?: string | null;
}

export const permissionsApi = {
  options(token: string): Promise<PermissionOptions> {
    return apiRequest<PermissionOptions>("/v1/permissions/options", {
      token,
    });
  },

  list(token: string, page: Page = {}): Promise<Collection<Permission>> {
    return apiRequest<Collection<Permission>>(
      withQuery("/v1/permissions", page),
      {
        token,
      },
    );
  },

  create(token: string, input: PermissionInput): Promise<Permission> {
    return apiRequest<Permission>("/v1/permissions", {
      method: "POST",
      token,
      body: input,
    });
  },

  update(
    token: string,
    permissionId: number,
    input: Partial<PermissionInput>,
  ): Promise<Permission> {
    return apiRequest<Permission>(`/v1/permissions/${permissionId}`, {
      method: "PUT",
      token,
      body: input,
    });
  },

  remove(token: string, permissionId: number): Promise<void> {
    return apiRequest<undefined>(`/v1/permissions/${permissionId}`, {
      method: "DELETE",
      token,
    });
  },
};
