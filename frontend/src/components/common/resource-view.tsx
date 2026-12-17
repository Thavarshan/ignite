import type { ReactNode } from "react";
import { AccessDenied } from "@/components/common/access-denied";
import { LoadError } from "@/components/common/load-error";

interface ResourceViewProps {
  allowed: boolean;
  error: unknown;
  loading: boolean;
  loaded: boolean;
  onRetry: () => void;
  skeleton: ReactNode;
  children: ReactNode;
}

/**
 * Chooses what a list page shows: an access message when the user may not view
 * the resource, an error with a retry button, a skeleton during the first load,
 * or the children.
 */
export function ResourceView({
  allowed,
  error,
  loading,
  loaded,
  onRetry,
  skeleton,
  children,
}: ResourceViewProps) {
  if (!allowed) {
    return <AccessDenied />;
  }
  if (error) {
    return <LoadError error={error} onRetry={onRetry} />;
  }
  if (loading && !loaded) {
    return skeleton;
  }
  return children;
}
