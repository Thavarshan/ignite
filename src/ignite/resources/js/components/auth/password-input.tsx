import { useState, type ComponentProps } from "react";
import { Eye, EyeOff } from "lucide-react";
import { Hint } from "@/components/common/hint";
import { Button } from "@/components/ui/button";
import {
  InputGroup,
  InputGroupAddon,
  InputGroupInput,
} from "@/components/ui/input-group";

/**
 * Password input with a button that shows or hides the characters, and a Caps
 * Lock warning under it while the key is on. Takes the props of an input.
 */
export function PasswordInput({
  onBlur,
  ...props
}: Omit<ComponentProps<typeof InputGroupInput>, "type">) {
  const [revealed, setRevealed] = useState(false);
  const [capsLock, setCapsLock] = useState(false);
  const label = revealed ? "Hide characters" : "Show characters";

  return (
    <>
      <InputGroup>
        <InputGroupInput
          {...props}
          type={revealed ? "text" : "password"}
          onKeyUp={(event) => {
            setCapsLock(event.getModifierState("CapsLock"));
          }}
          onBlur={(event) => {
            setCapsLock(false);
            onBlur?.(event);
          }}
        />
        <InputGroupAddon align="inline-end">
          <Hint label={revealed ? "Hide password" : "Show password"}>
            <Button
              type="button"
              variant="ghost"
              size="icon-xs"
              aria-label={label}
              aria-pressed={revealed}
              disabled={props.disabled}
              onClick={() => {
                setRevealed((current) => !current);
              }}
            >
              {revealed ? <EyeOff /> : <Eye />}
            </Button>
          </Hint>
        </InputGroupAddon>
      </InputGroup>
      {capsLock ? (
        <p className="text-xs text-amber-600 dark:text-amber-400">
          Caps Lock is on.
        </p>
      ) : null}
    </>
  );
}
