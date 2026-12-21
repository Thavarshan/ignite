/** Lower-cases and trims what the user typed into a search box. */
export function normalizeQuery(value: string): string {
  return value.trim().toLowerCase();
}

/**
 * True when the normalized query is empty or is found in any of the fields.
 * Empty and missing fields never match a non-empty query.
 */
export function matchesQuery(
  query: string,
  ...fields: (string | null | undefined)[]
): boolean {
  return (
    query === "" ||
    fields.some((field) => (field ?? "").toLowerCase().includes(query))
  );
}
