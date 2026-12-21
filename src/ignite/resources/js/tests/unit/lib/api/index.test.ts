import { describe, expect, it } from "vitest";
import * as api from "@/lib/api";
import { ApiError } from "@/lib/api/client";
import { authApi } from "@/lib/api/auth";
import { channelsApi } from "@/lib/api/channels";
import { permissionsApi } from "@/lib/api/permissions";
import { repliesApi } from "@/lib/api/replies";
import { rolesApi } from "@/lib/api/roles";
import { threadsApi } from "@/lib/api/threads";
import { usersApi } from "@/lib/api/users";
import { workflowsApi } from "@/lib/api/workflows";

describe("api barrel", () => {
  it("re-exports every client and the error class", () => {
    expect(api.ApiError).toBe(ApiError);
    expect(api.authApi).toBe(authApi);
    expect(api.channelsApi).toBe(channelsApi);
    expect(api.permissionsApi).toBe(permissionsApi);
    expect(api.repliesApi).toBe(repliesApi);
    expect(api.rolesApi).toBe(rolesApi);
    expect(api.threadsApi).toBe(threadsApi);
    expect(api.usersApi).toBe(usersApi);
    expect(api.workflowsApi).toBe(workflowsApi);
  });
});
