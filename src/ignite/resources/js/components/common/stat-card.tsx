import type { ReactNode } from "react";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";

interface StatCardProps {
  icon: ReactNode;
  label: string;
  value: ReactNode;
  detail?: string;
  loading?: boolean;
}

/**
 * Small card with an icon, a number or short value, and a label, for showing
 * a figure at a glance. While loading it shows a placeholder for the value.
 */
export function StatCard({
  icon,
  label,
  value,
  detail,
  loading = false,
}: StatCardProps) {
  return (
    <Card size="sm">
      <CardContent className="flex min-h-[60px] items-center gap-3">
        <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-accent text-accent-foreground [&_svg]:size-4">
          {icon}
        </span>
        <div className="grid min-w-0 grid-rows-[28px_16px_16px] leading-tight">
          {loading ? (
            <Skeleton className="h-7 w-12" />
          ) : (
            <p className="truncate text-xl font-semibold tracking-tight">
              {value}
            </p>
          )}
          <p className="truncate text-xs text-muted-foreground">{label}</p>
          {detail ? (
            <p className="truncate text-xs text-muted-foreground">{detail}</p>
          ) : (
            <span aria-hidden="true" />
          )}
        </div>
      </CardContent>
    </Card>
  );
}
