import { useState } from "react";
import { toast } from "sonner";
import { errorMessage } from "@/lib/errors";

export interface SaveAction {
  pending: boolean;
  run: <T>(
    request: () => Promise<T>,
    successMessage: string,
    onSuccess: (value: T) => void,
  ) => Promise<void>;
}

/**
 * Runs a save request for a dialog. While it runs, pending is true. On success
 * the success message is shown and onSuccess receives the result. On failure
 * the error message is shown as a toast.
 */
export function useSaveAction(): SaveAction {
  const [pending, setPending] = useState(false);

  async function run<T>(
    request: () => Promise<T>,
    successMessage: string,
    onSuccess: (value: T) => void,
  ) {
    setPending(true);
    try {
      const value = await request();
      toast.success(successMessage);
      onSuccess(value);
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setPending(false);
    }
  }

  return { pending, run };
}
