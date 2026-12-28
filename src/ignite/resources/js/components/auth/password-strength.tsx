import { Progress } from "@/components/ui/progress";
import { passwordStrength } from "@/lib/password";
import { cn } from "@/lib/utils";

const TONES = [
  "[&_[data-slot=progress-indicator]]:bg-destructive",
  "[&_[data-slot=progress-indicator]]:bg-destructive",
  "[&_[data-slot=progress-indicator]]:bg-warning",
  "[&_[data-slot=progress-indicator]]:bg-success",
  "[&_[data-slot=progress-indicator]]:bg-success",
];

/**
 * Meter under a new-password field that shows how strong the password looks.
 * It renders nothing until something is typed.
 */
export function PasswordStrengthMeter({ password }: { password: string }) {
  const { score, label } = passwordStrength(password);
  if (!password) {
    return null;
  }
  return (
    <div className="space-y-1" data-testid="password-strength">
      <Progress
        value={Math.max(score, 1) * 25}
        aria-label="Password strength"
        className={cn("h-1.5", TONES.at(score))}
      />
      <p className="text-xs text-muted-foreground">
        Strength: <span className="font-medium text-foreground">{label}</span>
      </p>
    </div>
  );
}
