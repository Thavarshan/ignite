import { useEffect } from "react";
import { useRouter } from "@/lib/router";
import { useAuth, type AuthStatus } from "@/contexts/auth-context";

/**
 * Redirects to target once the user is signed in. Returns the current auth
 * status so the page can show a loading state while it waits.
 */
export function useRedirectIfAuthenticated(target: string | null): AuthStatus {
  const { status } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (status !== "authenticated" || !target) {
      return;
    }
    void router.replace(target);
  }, [router, status, target]);

  return status;
}
