import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { cn } from "@/lib/utils";
import { initialsOf } from "@/lib/format";

// Literal class names so Tailwind generates them.
const TONES = [
  "bg-amber-100 text-amber-900",
  "bg-sky-100 text-sky-900",
  "bg-emerald-100 text-emerald-900",
  "bg-rose-100 text-rose-900",
  "bg-violet-100 text-violet-900",
  "bg-teal-100 text-teal-900",
];

function toneFor(name: string): string {
  let hash = 0;
  for (const character of name) {
    hash = (hash * 31 + character.charCodeAt(0)) % 997;
  }
  return TONES[hash % TONES.length];
}

interface UserAvatarProps {
  name: string;
  className?: string;
}

/**
 * Round avatar showing the user's initials. The background colour is picked
 * from the name, so the same name always gets the same colour.
 */
export function UserAvatar({ name, className }: UserAvatarProps) {
  return (
    <Avatar className={cn("size-8", className)}>
      <AvatarFallback className={cn("text-xs font-medium", toneFor(name))}>
        {initialsOf(name)}
      </AvatarFallback>
    </Avatar>
  );
}
