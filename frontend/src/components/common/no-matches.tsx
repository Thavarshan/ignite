/**
 * Note shown in place of a list when a search on the current page matches
 * nothing. subject names what was searched, such as "users".
 */
export function NoMatches({ subject }: { subject: string }) {
  return (
    <p className="rounded-xl border p-8 text-center text-sm text-muted-foreground">
      No {subject} on this page match your search.
    </p>
  );
}
