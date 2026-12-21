import type { ReactNode } from "react";
import { NoMatches } from "@/components/common/no-matches";
import { SearchField } from "@/components/common/search-field";
import { Pager } from "@/components/common/pager";
import { PAGE_SIZE } from "@/components/common/page-size";

interface PagedSectionProps {
  offset: number;
  count: number;
  onOffsetChange: (offset: number) => void;
  children: ReactNode;
  subject?: string;
  query?: string;
  onQueryChange?: (query: string) => void;
  empty?: boolean;
}

/**
 * Stacks a list above an offset pager that uses PAGE_SIZE. count is the number
 * of rows on the current page. With a subject and onQueryChange, a search box
 * sits on top, and a note replaces the list when empty is true (rows exist
 * but none match the search).
 */
export function PagedSection({
  offset,
  count,
  onOffsetChange,
  children,
  subject,
  query,
  onQueryChange,
  empty = false,
}: PagedSectionProps) {
  return (
    <div className="space-y-4">
      {onQueryChange && subject ? (
        <SearchField
          label={`Search ${subject}`}
          placeholder="Search this page"
          value={query ?? ""}
          onChange={onQueryChange}
        />
      ) : null}
      {empty && subject ? <NoMatches subject={subject} /> : null}
      {children}
      <Pager
        offset={offset}
        limit={PAGE_SIZE}
        count={count}
        onOffsetChange={onOffsetChange}
      />
    </div>
  );
}
