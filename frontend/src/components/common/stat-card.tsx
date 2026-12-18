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
    <Card>
      <CardContent className="flex items-center gap-4 pt-6">
        <span className="flex size-10 shrink-0 items-center justify-center rounded-lg bg-accent text-accent-foreground [&_svg]:size-5">
          {icon}
        </span>
        <div className="min-w-0 leading-tight">
          {loading ? (
            <Skeleton className="h-7 w-12" />
          ) : (
            <p className="text-2xl font-semibold tracking-tight">{value}</p>
          )}
          <p className="text-sm text-muted-foreground">{label}</p>
          {detail ? (
            <p className="truncate text-xs text-muted-foreground">{detail}</p>
          ) : null}
        </div>
      </CardContent>
    </Card>
  );
}
