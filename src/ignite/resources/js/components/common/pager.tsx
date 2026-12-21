import {
  Pagination,
  PaginationContent,
  PaginationItem,
  PaginationNext,
  PaginationPrevious,
} from "@/components/ui/pagination";

interface PagerProps {
  offset: number;
  limit: number;
  count: number;
  onOffsetChange: (offset: number) => void;
}

/** Offset pager. The API does not return totals, so "next" is enabled when a
 * full page was received. */
export function Pager({ offset, limit, count, onOffsetChange }: PagerProps) {
  const hasPrevious = offset > 0;
  const hasNext = count >= limit;

  if (!hasPrevious && !hasNext) {
    return null;
  }

  return (
    <Pagination className="justify-end">
      <PaginationContent>
        <PaginationItem>
          <PaginationPrevious
            href="#"
            aria-disabled={!hasPrevious}
            className={
              hasPrevious ? undefined : "pointer-events-none opacity-50"
            }
            onClick={(event) => {
              event.preventDefault();
              if (hasPrevious) {
                onOffsetChange(Math.max(0, offset - limit));
              }
            }}
          />
        </PaginationItem>
        <PaginationItem>
          <PaginationNext
            href="#"
            aria-disabled={!hasNext}
            className={hasNext ? undefined : "pointer-events-none opacity-50"}
            onClick={(event) => {
              event.preventDefault();
              if (hasNext) {
                onOffsetChange(offset + limit);
              }
            }}
          />
        </PaginationItem>
      </PaginationContent>
    </Pagination>
  );
}
