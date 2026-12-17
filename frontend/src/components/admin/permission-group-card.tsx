import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import type { Permission } from "@/lib/api";

interface PermissionGroupCardProps {
  resource: string;
  permissions: Permission[];
  selected: Set<number>;
  canUpdate: boolean;
  onToggle: (permissionId: number, checked: boolean) => void;
}

/**
 * Card listing the permissions for one resource as checkboxes. Checked boxes
 * are the permissions the role grants. The boxes are disabled when canUpdate is
 * false.
 */
export function PermissionGroupCard({
  resource,
  permissions,
  selected,
  canUpdate,
  onToggle,
}: PermissionGroupCardProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base capitalize">{resource}</CardTitle>
        <CardDescription>
          {permissions.length} permission
          {permissions.length === 1 ? "" : "s"}
        </CardDescription>
      </CardHeader>
      <CardContent className="space-y-3">
        {permissions.map((permission) => (
          <div key={permission.id} className="flex items-start gap-3">
            <Checkbox
              id={`permission-${permission.id}`}
              disabled={!canUpdate}
              checked={selected.has(permission.id)}
              onCheckedChange={(value) => {
                onToggle(permission.id, value === true);
              }}
            />
            <div className="grid gap-0.5">
              <Label
                htmlFor={`permission-${permission.id}`}
                className="font-mono text-xs"
              >
                {permission.name}
              </Label>
              {permission.description ? (
                <span className="text-xs text-muted-foreground">
                  {permission.description}
                </span>
              ) : null}
            </div>
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
