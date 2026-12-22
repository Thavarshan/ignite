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
  total?: number;
  loading?: boolean;
  onOffsetChange: (offset: number) => void;
}

/** Offset pager for APIs with or without a total count. */
export function Pager({
  offset,
  limit,
  count,
  total,
  loading = false,
  onOffsetChange,
}: PagerProps) {
  const hasPrevious = offset > 0;
  const hasNext = total === undefined ? count >= limit : offset + count < total;
  const canGoPrevious = hasPrevious && !loading;
  const canGoNext = hasNext && !loading;

  if (!hasPrevious && !hasNext) {
    return null;
  }

  return (
    <Pagination className="justify-end">
      <PaginationContent>
        <PaginationItem>
          <PaginationPrevious
            href="#"
            aria-disabled={!canGoPrevious}
            className={
              canGoPrevious ? undefined : "pointer-events-none opacity-50"
            }
            onClick={(event) => {
              event.preventDefault();
              if (canGoPrevious) {
                onOffsetChange(Math.max(0, offset - limit));
              }
            }}
          />
        </PaginationItem>
        <PaginationItem>
          <PaginationNext
            href="#"
            aria-disabled={!canGoNext}
            className={canGoNext ? undefined : "pointer-events-none opacity-50"}
            onClick={(event) => {
              event.preventDefault();
              if (canGoNext) {
                onOffsetChange(offset + limit);
              }
            }}
          />
        </PaginationItem>
      </PaginationContent>
    </Pagination>
  );
}
