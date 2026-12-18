import type { ComponentProps, ReactNode } from "react";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";

interface HintProps extends Omit<ComponentProps<"button">, "children"> {
  label: ReactNode;
  side?: "top" | "right" | "bottom" | "left";
  children: ReactNode;
}

/**
 * Shows label in a tooltip when the child is hovered or focused. The child
 * must be a single element that can take a ref, such as a button or link.
 * Other props are passed to the child, so a Hint can sit inside a dialog or
 * menu trigger.
 */
export function Hint({ label, side = "top", children, ...props }: HintProps) {
  return (
    <Tooltip>
      <TooltipTrigger asChild {...props}>
        {children}
      </TooltipTrigger>
      <TooltipContent side={side}>{label}</TooltipContent>
    </Tooltip>
  );
}
