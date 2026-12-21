import { ApiError } from "@/lib/api";

/**
 * Returns a message that is safe to show to the user. Falls back to a generic
 * message for unknown errors.
 */
export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    return error.message;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "Something went wrong. Please try again.";
}
