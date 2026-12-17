/**
 * Returns the path unchanged if it is a safe, same-site path, or null
 * otherwise. Protocol-relative URLs, backslashes, and the login and register
 * pages are rejected.
 */
export function safeNextPath(
  value: string | string[] | undefined,
): string | null {
  const candidate = Array.isArray(value) ? value[0] : value;
  if (!candidate) {
    return null;
  }
  if (!candidate.startsWith("/") || candidate.startsWith("//")) {
    return null;
  }
  if (candidate.includes("\\")) {
    return null;
  }
  if (
    candidate === "/login" ||
    candidate.startsWith("/login?") ||
    candidate === "/register" ||
    candidate.startsWith("/register?")
  ) {
    return null;
  }
  return candidate;
}

/**
 * Appends the next path to an auth page path as a next query parameter. When
 * nextPath is null, the path is returned unchanged.
 */
export function withNextPath(path: string, nextPath: string | null): string {
  return nextPath ? `${path}?next=${encodeURIComponent(nextPath)}` : path;
}
