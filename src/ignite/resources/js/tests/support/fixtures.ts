import type { Collection } from "@/lib/api/types";
import type {
  Channel,
  Permission,
  PermissionOptions,
  Reply,
  Role,
  Thread,
  User,
  WorkflowRun,
} from "@/lib/api";

const TIMESTAMP = "2026-01-02T03:04:05.000Z";

/**
 * Creates a user record. Any field can be overridden.
 */
export function makeUser(overrides: Partial<User> = {}): User {
  return {
    id: 1,
    name: "Ada Lovelace",
    username: "ada-lovelace",
    email: "ada@example.com",
    created_at: TIMESTAMP,
    ...overrides,
  };
}

/**
 * Creates a role record. Any field can be overridden.
 */
export function makeRole(overrides: Partial<Role> = {}): Role {
  return {
    id: 1,
    name: "User",
    slug: "user",
    description: "Default role.",
    created_at: TIMESTAMP,
    updated_at: TIMESTAMP,
    ...overrides,
  };
}

/** The resources and actions the permissions API offers. */
export const permissionOptions: PermissionOptions = {
  resources: [
    "users",
    "roles",
    "permissions",
    "channels",
    "threads",
    "replies",
  ],
  actions: ["read", "create", "update", "delete"],
};

/**
 * Creates a permission record. Any field can be overridden.
 */
export function makePermission(
  overrides: Partial<Permission> = {},
): Permission {
  return {
    id: 1,
    name: "threads:read",
    resource: "threads",
    action: "read",
    description: "Read threads.",
    created_at: TIMESTAMP,
    updated_at: TIMESTAMP,
    ...overrides,
  };
}

/**
 * Creates a channel record. Any field can be overridden.
 */
export function makeChannel(overrides: Partial<Channel> = {}): Channel {
  return {
    id: 1,
    name: "General",
    slug: "general",
    description: "Everything else.",
    created_at: TIMESTAMP,
    updated_at: TIMESTAMP,
    ...overrides,
  } as Channel;
}

/**
 * Creates a thread record. Any field can be overridden.
 */
export function makeThread(overrides: Partial<Thread> = {}): Thread {
  return {
    id: 1,
    slug: "first-thread",
    title: "First thread",
    body: "Hello forum.",
    channel_slug: "general",
    author: makeUser(),
    assigned_to: null,
    created_at: TIMESTAMP,
    updated_at: TIMESTAMP,
    ...overrides,
  } as Thread;
}

/**
 * Creates a reply record. Any field can be overridden.
 */
export function makeReply(overrides: Partial<Reply> = {}): Reply {
  return {
    id: 1,
    body: "A reply.",
    author: makeUser(),
    created_at: TIMESTAMP,
    updated_at: TIMESTAMP,
    ...overrides,
  } as Reply;
}

/**
 * Creates a workflow run record. Any field can be overridden.
 */
export function makeRun(overrides: Partial<WorkflowRun> = {}): WorkflowRun {
  return {
    run_id: "11111111-1111-1111-1111-111111111111",
    status: "completed",
    prompt: "Summarize Ignite",
    model: "gpt-test",
    response: "Ignite is a forum.",
    error: null,
    ...overrides,
  };
}

/**
 * Wraps items in the collection shape the API returns.
 */
export function collection<T>(data: T[]): Collection<T> {
  return { data };
}
