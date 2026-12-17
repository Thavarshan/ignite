import { Skeleton } from "@/components/ui/skeleton";

interface ListSkeletonProps {
  rows: number;
  rowClassName: string;
  containerClassName?: string;
}

/**
 * Stack of placeholder rows shown while a list loads for the first time.
 */
export function ListSkeleton({
  rows,
  rowClassName,
  containerClassName = "space-y-2",
}: ListSkeletonProps) {
  return (
    <div className={containerClassName}>
      {Array.from({ length: rows }, (_, index) => (
        <Skeleton key={index} className={rowClassName} />
      ))}
    </div>
  );
}
