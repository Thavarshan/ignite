import { useRouter } from "@/lib/router";
import { useRedirectIfAuthenticated } from "@/hooks/use-redirect-if-authenticated";
import { safeNextPath } from "@/lib/navigation";

export interface AuthPageState {
  nextPath: string | null;
  checking: boolean;
}

/**
 * Reads the safe next path from the query string and redirects signed-in users
 * to it, or to the dashboard. checking is true while the session is being
 * resolved, so the page can show a loader instead of its form.
 */
export function useAuthPage(): AuthPageState {
  const router = useRouter();
  const nextPath = router.isReady ? safeNextPath(router.query.next) : null;
  const destination = nextPath ?? "/dashboard";
  const status = useRedirectIfAuthenticated(
    router.isReady ? destination : null,
  );

  return {
    nextPath,
    checking: status === "loading" || status === "authenticated",
  };
}
