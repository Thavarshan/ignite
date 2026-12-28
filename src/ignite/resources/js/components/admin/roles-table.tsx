import Link from "@/lib/link";
import { KeyRound, Pencil } from "lucide-react";
import { Hint } from "@/components/common/hint";
import { RoleDialog } from "@/components/admin/role-dialog";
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
import type { Role } from "@/lib/api";

interface RolesTableProps {
  roles: Role[];
  token: string;
  canUpdate: boolean;
  canReadPermissions: boolean;
  canDelete: boolean;
  onDelete: (roleId: number) => Promise<void>;
  onSaved: () => void;
}

/**
 * Bordered table of roles. When canUpdate is true each row can be edited and
 * links to the role's permissions page. When canDelete is true each row offers
 * a confirmed delete.
 */
export function RolesTable({
  roles,
  token,
  canUpdate,
  canReadPermissions,
  canDelete,
  onDelete,
  onSaved,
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
                {canReadPermissions ? (
                  <Link
                    href={`/admin/roles/${role.id}`}
                    className="font-medium hover:underline"
                  >
                    {role.name}
                  </Link>
                ) : (
                  <span className="font-medium">{role.name}</span>
                )}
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
                    <RoleDialog
                      token={token}
                      role={role}
                      onSaved={onSaved}
                      trigger={
                        <Hint label="Change the name or description">
                          <Button variant="ghost" size="sm">
                            <Pencil />
                            Edit
                          </Button>
                        </Hint>
                      }
                    />
                  ) : null}
                  {canReadPermissions ? (
                    <Hint label="Choose what this role grants">
                      <Button asChild variant="ghost" size="sm">
                        <Link href={`/admin/roles/${role.id}`}>
                          <KeyRound />
                          Permissions
                        </Link>
                      </Button>
                    </Hint>
                  ) : null}
                  {canDelete ? (
                    <DeleteButton
                      title={`Delete ${role.name}?`}
                      description="Users who hold this role lose the permissions it grants."
                      onConfirm={() => onDelete(role.id)}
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
