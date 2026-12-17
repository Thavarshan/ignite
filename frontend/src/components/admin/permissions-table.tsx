import { Trash2 } from "lucide-react";
import { ConfirmDialog } from "@/components/common/confirm-dialog";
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
  canDelete: boolean;
  onDelete: (permissionId: number) => Promise<void>;
}

/**
 * Bordered table of permissions. Each row offers a confirmed delete action when
 * canDelete is true.
 */
export function PermissionsTable({
  permissions,
  canDelete,
  onDelete,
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
                <Badge variant="outline" className="font-mono">
                  {permission.name}
                </Badge>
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
                {canDelete ? (
                  <ConfirmDialog
                    title={`Delete ${permission.name}?`}
                    description="Roles that grant this permission will no longer grant it."
                    onConfirm={() => onDelete(permission.id)}
                    trigger={
                      <Button
                        variant="ghost"
                        size="sm"
                        className="text-destructive"
                      >
                        <Trash2 />
                        Delete
                      </Button>
                    }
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
