import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { formatDateTime, formatRelative } from "@/lib/format";
import { cn } from "@/lib/utils";

interface RelativeTimeProps {
  value: string;
  className?: string;
}

/**
 * A time shown as "3 hours ago". Hovering or focusing it shows the exact date
 * and time in a tooltip.
 */
export function RelativeTime({ value, className }: RelativeTimeProps) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>
        <time
          dateTime={value}
          className={cn("cursor-default", className)}
          tabIndex={0}
        >
          {formatRelative(value)}
        </time>
      </TooltipTrigger>
      <TooltipContent>{formatDateTime(value)}</TooltipContent>
    </Tooltip>
  );
}
