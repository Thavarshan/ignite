import { getJson } from "./api";
import { collection, makeRole, makeUser } from "./fixtures";
import type { Permission, Role, User } from "@/lib/api";

export const TOKEN = "test-token";

interface SessionOptions {
  user?: User;
  roles?: Role[];
  permissions?: Permission[];
}

/**
 * Stores a token in local storage and returns the handlers that answer the
 * calls the auth provider makes when the session is restored: the current
 * user, their roles, and their permissions.
 */
export function signIn(options: SessionOptions = {}) {
  const user = options.user ?? makeUser();
  const roles = options.roles ?? [makeRole()];
  const permissions = options.permissions ?? [];
  window.localStorage.setItem("ignite.token", TOKEN);
  return [
    getJson("/v1/me", user),
    getJson(`/v1/users/${user.username}/roles`, collection(roles)),
    getJson(`/v1/users/${user.username}/permissions`, collection(permissions)),
  ];
}

/**
 * Returns a role with the admin slug, which grants every permission.
 */
function adminRole(): Role {
  return makeRole({ id: 99, name: "Admin", slug: "admin" });
}

/**
 * Returns handlers for a signed-in administrator.
 */
export function signInAsAdmin(user: User = makeUser()) {
  return signIn({ user, roles: [adminRole()] });
}
