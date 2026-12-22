import { apiRequest, withQuery } from "./client";
import type {
  Collection,
  CreateUserInput,
  Page,
  Permission,
  Role,
  UpdateUserInput,
  User,
  UserActivityPage,
  UserProfile,
} from "./types";

export const usersApi = {
  list(token: string, page: Page = {}): Promise<Collection<User>> {
    return apiRequest<Collection<User>>(withQuery("/v1/users", page), {
      token,
    });
  },

  create(token: string, input: CreateUserInput): Promise<User> {
    return apiRequest<User>("/v1/users", {
      method: "POST",
      token,
      body: input,
    });
  },

  get(token: string, username: string): Promise<UserProfile> {
    return apiRequest<UserProfile>(`/v1/users/${username}`, { token });
  },

  activity(
    token: string,
    username: string,
    page: Page = {},
  ): Promise<UserActivityPage> {
    return apiRequest<UserActivityPage>(
      withQuery(`/v1/users/${username}/activity`, page),
      { token },
    );
  },

  update(
    token: string,
    username: string,
    input: UpdateUserInput,
  ): Promise<User> {
    return apiRequest<User>(`/v1/users/${username}`, {
      method: "PUT",
      token,
      body: input,
    });
  },

  resendInvitation(token: string, username: string): Promise<void> {
    return apiRequest<undefined>(`/v1/users/${username}/invitation`, {
      method: "POST",
      token,
    });
  },

  remove(token: string, username: string): Promise<void> {
    return apiRequest<undefined>(`/v1/users/${username}`, {
      method: "DELETE",
      token,
    });
  },

  roles(token: string, username: string): Promise<Collection<Role>> {
    return apiRequest<Collection<Role>>(`/v1/users/${username}/roles`, {
      token,
    });
  },

  syncRoles(
    token: string,
    username: string,
    roleIds: number[],
  ): Promise<Collection<Role>> {
    return apiRequest<Collection<Role>>(`/v1/users/${username}/roles`, {
      method: "PUT",
      token,
      body: { role_ids: roleIds },
    });
  },

  permissions(
    token: string,
    username: string,
  ): Promise<Collection<Permission>> {
    return apiRequest<Collection<Permission>>(
      `/v1/users/${username}/permissions`,
      { token },
    );
  },
};
