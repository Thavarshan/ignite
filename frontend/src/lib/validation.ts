const EMAIL_PATTERN = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

// bcrypt hashes at most 72 bytes of a password, so the API rejects more.
const MAX_PASSWORD_BYTES = 72;

/**
 * Returns an error message if the name is blank or too long, or null if it is
 * valid.
 */
export function validateName(value: string): string | null {
  if (!value.trim()) {
    return "Name is required.";
  }
  if (value.length > 255) {
    return "Name must be at most 255 characters.";
  }
  return null;
}

/**
 * Returns an error message if the email is blank, has the wrong length, or is
 * not shaped like an address, or null if it is valid.
 */
export function validateEmail(value: string): string | null {
  if (!value.trim()) {
    return "Email is required.";
  }
  if (value.length < 3 || value.length > 255) {
    return "Email must be between 3 and 255 characters.";
  }
  if (!EMAIL_PATTERN.test(value)) {
    return "Enter a valid email address.";
  }
  return null;
}

/**
 * Returns an error message if the password is empty, shorter than minLength, or
 * longer than 72 bytes (UTF-8), or null if it is valid. The label is used in
 * the messages.
 */
export function validatePassword(
  value: string,
  options: { label?: string; minLength?: number } = {},
): string | null {
  const label = options.label ?? "Password";
  const minLength = options.minLength ?? 1;

  if (!value) {
    return `${label} is required.`;
  }
  if (value.length < minLength) {
    return `${label} must be at least ${minLength} characters.`;
  }
  if (new TextEncoder().encode(value).length > MAX_PASSWORD_BYTES) {
    return `${label} must be at most ${MAX_PASSWORD_BYTES} bytes.`;
  }
  return null;
}

/**
 * Keeps the entries that have an error message, so a form can list every
 * check at once and only the failing fields remain.
 */
export function collectErrors(
  results: Record<string, string | null>,
): Record<string, string> {
  return Object.fromEntries(
    Object.entries(results).filter((entry): entry is [string, string] =>
      Boolean(entry[1]),
    ),
  );
}

/**
 * Returns the missing message if the confirmation is empty, the mismatch
 * message if it differs from the value, or null if the two match.
 */
export function validateConfirmation(
  value: string,
  confirmation: string,
  messages: { missing: string; mismatch: string },
): string | null {
  if (!confirmation) {
    return messages.missing;
  }
  return value === confirmation ? null : messages.mismatch;
}
