import { useEffect } from "react";
import { useRouter } from "@/lib/router";
import { useAuth } from "@/contexts/auth-context";
import { safeNextPath } from "@/lib/navigation";
import type { AuthStatus } from "@/contexts/auth-context";
import type { User } from "@/lib/api";

export interface RequireAuthResult {
  status: AuthStatus;
  user: User | null;
  token: string | null;
}

/**
 * Sends signed-out users to the login page, keeping the current path as the
 * next parameter when it is safe. Pass false as enabled to skip the redirect.
 */
export function useRequireAuth(enabled = true): RequireAuthResult {
  const { status, user, token } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!enabled || status !== "unauthenticated") {
      return;
    }

    const next = safeNextPath(router.asPath);
    void router.replace(
      next ? { pathname: "/login", query: { next } } : "/login",
    );
  }, [enabled, router, status]);

  return { status, user, token };
}
