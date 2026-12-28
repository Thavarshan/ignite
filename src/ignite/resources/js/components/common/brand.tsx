import { Flame } from "lucide-react";
import Link from "@/lib/link";
import { cn } from "@/lib/utils";

interface BrandProps {
  href: string;
  className?: string;
}

/** Consistent Ignite wordmark and flame mark for public and signed-in pages. */
export function Brand({ href, className }: BrandProps) {
  return (
    <Link
      href={href}
      className={cn(
        "flex shrink-0 items-center gap-2 font-semibold tracking-tight",
        className,
      )}
    >
      <span className="flex size-7 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-sm">
        <Flame aria-hidden="true" className="size-4" />
      </span>
      Ignite
    </Link>
  );
}
