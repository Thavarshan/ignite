const TOKEN_STORAGE_KEY = "ignite.token";

/**
 * Reads the saved API token from local storage. Returns null on the server or
 * when storage is unavailable.
 */
export function readStoredToken(): string | null {
  if (typeof window === "undefined") {
    return null;
  }

  try {
    return window.localStorage.getItem(TOKEN_STORAGE_KEY);
  } catch {
    return null;
  }
}

/**
 * Saves the API token to local storage, or removes it when given null. Does
 * nothing on the server.
 */
export function writeStoredToken(value: string | null): void {
  if (typeof window === "undefined") {
    return;
  }

  try {
    if (value === null) {
      window.localStorage.removeItem(TOKEN_STORAGE_KEY);
    } else {
      window.localStorage.setItem(TOKEN_STORAGE_KEY, value);
    }
  } catch {
    // Storage may be unavailable (for example in private browsing).
  }
}
