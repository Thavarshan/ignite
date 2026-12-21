import { Pencil } from "lucide-react";
import { CopyButton } from "@/components/common/copy-button";
import { Hint } from "@/components/common/hint";
import { PermissionDialog } from "@/components/admin/permission-dialog";
import { DeleteButton } from "@/components/common/delete-button";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { Permission } from "@/lib/api";

interface PermissionsTableProps {
  permissions: Permission[];
  token: string;
  canUpdate: boolean;
  canDelete: boolean;
  onDelete: (permissionId: number) => Promise<void>;
  onSaved: (permission: Permission) => void;
}

/**
 * Bordered table of permissions. Each row can be edited when canUpdate is true,
 * and offers a confirmed delete action when canDelete is true.
 */
export function PermissionsTable({
  permissions,
  token,
  canUpdate,
  canDelete,
  onDelete,
  onSaved,
}: PermissionsTableProps) {
  return (
    <div className="rounded-xl border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Permission</TableHead>
            <TableHead className="hidden sm:table-cell">Resource</TableHead>
            <TableHead className="hidden sm:table-cell">Action</TableHead>
            <TableHead className="hidden md:table-cell">Description</TableHead>
            <TableHead className="text-right">Actions</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {permissions.map((permission) => (
            <TableRow key={permission.id}>
              <TableCell>
                <span className="flex items-center gap-1">
                  <Badge variant="outline" className="font-mono">
                    {permission.name}
                  </Badge>
                  <CopyButton
                    value={permission.name}
                    label="Copy permission name"
                  />
                </span>
              </TableCell>
              <TableCell className="hidden capitalize sm:table-cell">
                {permission.resource}
              </TableCell>
              <TableCell className="hidden capitalize sm:table-cell">
                {permission.action}
              </TableCell>
              <TableCell className="hidden text-muted-foreground md:table-cell">
                {permission.description ?? "—"}
              </TableCell>
              <TableCell className="text-right">
                {canUpdate ? (
                  <PermissionDialog
                    token={token}
                    permission={permission}
                    onSaved={onSaved}
                    trigger={
                      <Hint label="Change the description">
                        <Button variant="ghost" size="sm">
                          <Pencil />
                          Edit
                        </Button>
                      </Hint>
                    }
                  />
                ) : null}
                {canDelete ? (
                  <DeleteButton
                    title={`Delete ${permission.name}?`}
                    description="Roles that grant this permission will no longer grant it."
                    onConfirm={() => onDelete(permission.id)}
                  />
                ) : null}
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
