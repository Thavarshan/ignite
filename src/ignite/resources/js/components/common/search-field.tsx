import { Search, X } from "lucide-react";
import { Hint } from "@/components/common/hint";
import { Button } from "@/components/ui/button";
import {
  InputGroup,
  InputGroupAddon,
  InputGroupInput,
} from "@/components/ui/input-group";
import { cn } from "@/lib/utils";

interface SearchFieldProps {
  label: string;
  placeholder: string;
  value: string;
  onChange: (value: string) => void;
  className?: string;
  clearLabel?: string;
}

/**
 * Search box with a search icon and a clear button that appears once
 * something is typed.
 */
export function SearchField({
  label,
  placeholder,
  value,
  onChange,
  className,
  clearLabel = "Clear search",
}: SearchFieldProps) {
  return (
    <InputGroup className={cn("max-w-xs bg-card", className)}>
      <InputGroupAddon>
        <Search />
      </InputGroupAddon>
      <InputGroupInput
        aria-label={label}
        placeholder={placeholder}
        value={value}
        onChange={(event) => {
          onChange(event.target.value);
        }}
      />
      {value ? (
        <InputGroupAddon align="inline-end">
          <Hint label={clearLabel}>
            <Button
              type="button"
              variant="ghost"
              size="icon-xs"
              aria-label={clearLabel}
              onClick={() => {
                onChange("");
              }}
            >
              <X />
            </Button>
          </Hint>
        </InputGroupAddon>
      ) : null}
    </InputGroup>
  );
}
