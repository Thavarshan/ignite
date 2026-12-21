import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";

interface GrantSummaryProps {
  granted: number;
  total: number;
  dirty: boolean;
  onDiscard: () => void;
}

/**
 * Strip above a role's permission groups: how many permissions the role grants
 * out of all of them, with a bar, and a marker with a Discard button while
 * there are unsaved changes.
 */
export function GrantSummary({
  granted,
  total,
  dirty,
  onDiscard,
}: GrantSummaryProps) {
  return (
    <div className="flex flex-wrap items-center gap-4 rounded-xl border bg-card p-4">
      <div className="min-w-48 flex-1 space-y-2">
        <p className="text-sm font-medium">
          {granted} of {total} permissions granted
        </p>
        <Progress
          aria-label="Share of permissions granted"
          value={total === 0 ? 0 : (granted / total) * 100}
        />
      </div>
      {dirty ? (
        <div className="flex items-center gap-2">
          <Badge variant="secondary">Unsaved changes</Badge>
          <Button variant="ghost" size="sm" onClick={onDiscard}>
            Discard
          </Button>
        </div>
      ) : null}
    </div>
  );
}
