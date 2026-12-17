import Link from "next/link";
import { Pencil, Trash2 } from "lucide-react";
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
import type { Role } from "@/lib/api";

interface RolesTableProps {
  roles: Role[];
  canUpdate: boolean;
  canDelete: boolean;
  onDelete: (roleId: number) => Promise<void>;
}

/**
 * Bordered table of roles. Each row links to the role's permissions page when
 * canUpdate is true, and offers a confirmed delete when canDelete is true.
 */
export function RolesTable({
  roles,
  canUpdate,
  canDelete,
  onDelete,
}: RolesTableProps) {
  return (
    <div className="rounded-xl border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Role</TableHead>
            <TableHead className="hidden md:table-cell">Description</TableHead>
            <TableHead className="text-right">Actions</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {roles.map((role) => (
            <TableRow key={role.id}>
              <TableCell>
                <Link
                  href={`/admin/roles/${role.id}`}
                  className="font-medium hover:underline"
                >
                  {role.name}
                </Link>
                <div className="mt-1">
                  <Badge variant="outline">{role.slug}</Badge>
                </div>
              </TableCell>
              <TableCell className="hidden text-muted-foreground md:table-cell">
                {role.description ?? "—"}
              </TableCell>
              <TableCell className="text-right">
                <div className="flex justify-end gap-1">
                  {canUpdate ? (
                    <Button asChild variant="ghost" size="sm">
                      <Link href={`/admin/roles/${role.id}`}>
                        <Pencil />
                        Permissions
                      </Link>
                    </Button>
                  ) : null}
                  {canDelete ? (
                    <ConfirmDialog
                      title={`Delete ${role.name}?`}
                      description="Users who hold this role lose the permissions it grants."
                      onConfirm={() => onDelete(role.id)}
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
                </div>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
