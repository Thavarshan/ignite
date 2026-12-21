import { ApiError } from "@/lib/api/client";

export interface FormErrorDescription {
  message: string | null;
  fields: Record<string, string>;
}

/**
 * Splits an API error into a form-level message and per-field messages. When
 * knownFields is given, field errors for other fields are dropped.
 */
export function describeFormError(
  error: unknown,
  knownFields?: readonly string[],
): FormErrorDescription {
  if (!(error instanceof ApiError)) {
    return {
      message: "Something went wrong. Please try again.",
      fields: {},
    };
  }

  const isKnown = (field: string) =>
    knownFields === undefined || knownFields.includes(field);
  const fields = new Map<string, string>();

  for (const [field, messages] of Object.entries(error.errors ?? {})) {
    const first = messages[0];
    if (first && isKnown(field)) {
      fields.set(field, first);
    }
  }

  if (error.code === "email_already_registered" && isKnown("email")) {
    fields.set("email", error.message);
  }

  return {
    message: fields.size > 0 ? null : error.message,
    fields: Object.fromEntries(fields),
  };
}
