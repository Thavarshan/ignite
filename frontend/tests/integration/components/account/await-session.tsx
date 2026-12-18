import { render } from "@testing-library/react";
import type { ReactNode } from "react";
import { AuthProvider, useAuth } from "@/contexts/auth-context";

function AwaitSession({ children }: { children: ReactNode }) {
  const { status } = useAuth();
  return status === "loading" ? null : children;
}

/**
 * Renders the UI inside an AuthProvider once the stored session has been
 * restored, so that actions which need the signed-in user can run.
 */
export function renderSignedIn(ui: ReactNode) {
  return render(
    <AuthProvider>
      <AwaitSession>{ui}</AwaitSession>
    </AuthProvider>,
  );
}
