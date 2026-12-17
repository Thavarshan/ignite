import type { ReactNode } from "react";
import { Pager } from "@/components/common/pager";
import { PAGE_SIZE } from "@/components/common/page-size";

interface PagedSectionProps {
  offset: number;
  count: number;
  onOffsetChange: (offset: number) => void;
  children: ReactNode;
}

/**
 * Stacks a list above an offset pager that uses PAGE_SIZE. count is the number
 * of rows on the current page.
 */
export function PagedSection({
  offset,
  count,
  onOffsetChange,
  children,
}: PagedSectionProps) {
  return (
    <div className="space-y-4">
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
