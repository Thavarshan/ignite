/**
 * Builds the request body for a record with a name and an optional description.
 * Whitespace is trimmed, and an empty description is sent as null.
 */
export function namedInput(name: string, description: string) {
  return {
    name: name.trim(),
    description: description.trim() || null,
  };
}
