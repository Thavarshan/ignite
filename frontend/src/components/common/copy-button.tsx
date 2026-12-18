import { useState } from "react";
import { Check, Copy } from "lucide-react";
import { toast } from "sonner";
import { Hint } from "@/components/common/hint";
import { Button } from "@/components/ui/button";

interface CopyButtonProps {
  value: string;
  label: string;
  className?: string;
}

/**
 * Icon button that copies value to the clipboard and briefly shows a check
 * mark. label names what is copied, for the tooltip and screen readers.
 */
export function CopyButton({ value, label, className }: CopyButtonProps) {
  const [copied, setCopied] = useState(false);

  function copy() {
    navigator.clipboard.writeText(value).then(
      () => {
        setCopied(true);
        toast.success(`${label} copied`);
        setTimeout(() => {
          setCopied(false);
        }, 1500);
      },
      () => {
        toast.error(`${label} could not be copied.`);
      },
    );
  }

  return (
    <Hint label={copied ? "Copied" : label}>
      <Button
        type="button"
        variant="ghost"
        size="icon-sm"
        className={className}
        aria-label={label}
        onClick={copy}
      >
        {copied ? <Check /> : <Copy />}
      </Button>
    </Hint>
  );
}
