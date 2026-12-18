import Link from "next/link";
import { Mail, Pencil, ShieldCheck } from "lucide-react";
import { UserDialog } from "@/components/admin/user-dialog";
import { UserRolesDialog } from "@/components/admin/user-roles-dialog";
import { DeleteButton } from "@/components/common/delete-button";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { User } from "@/lib/api";
import { formatDateTime } from "@/lib/format";

interface UsersTableProps {
  users: User[];
  token: string;
  canUpdate: boolean;
  canDelete: boolean;
  canInvite: boolean;
  onDelete: (username: string) => Promise<void>;
  onResendInvitation: (user: User) => Promise<void>;
  onSaved: () => void;
}

/**
 * Bordered table of users with name, email, join date, and per-row actions.
 * Editing and role changes need canUpdate, and a confirmed delete needs
 * canDelete. Users who have not set a password can be sent a fresh invitation
 * with canInvite.
 */
export function UsersTable({
  users,
  token,
  canUpdate,
  canDelete,
  canInvite,
  onDelete,
  onResendInvitation,
  onSaved,
}: UsersTableProps) {
  return (
    <div className="rounded-xl border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>Name</TableHead>
            <TableHead className="hidden md:table-cell">Email</TableHead>
            <TableHead className="hidden sm:table-cell">Joined</TableHead>
            <TableHead className="text-right">Access</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {users.map((user) => (
            <TableRow key={user.id}>
              <TableCell>
                <Link
                  href={`/users/${user.username}`}
                  className="font-medium hover:underline"
                >
                  {user.name}
                </Link>
                <p className="text-xs text-muted-foreground">
                  @{user.username}
                </p>
                <p className="text-xs text-muted-foreground md:hidden">
                  {user.email}
                </p>
              </TableCell>
              <TableCell className="hidden text-muted-foreground md:table-cell">
                {user.email}
              </TableCell>
              <TableCell className="hidden text-muted-foreground sm:table-cell">
                {formatDateTime(user.created_at)}
              </TableCell>
              <TableCell className="text-right">
                <div className="flex justify-end gap-1">
                  {canUpdate ? (
                    <UserDialog
                      token={token}
                      user={user}
                      onSaved={onSaved}
                      trigger={
                        <Button variant="ghost" size="sm">
                          <Pencil />
                          Edit
                        </Button>
                      }
                    />
                  ) : null}
                  {canUpdate ? (
                    <UserRolesDialog
                      token={token}
                      user={user}
                      onSaved={onSaved}
                      trigger={
                        <Button variant="outline" size="sm">
                          <ShieldCheck />
                          Roles
                        </Button>
                      }
                    />
                  ) : null}
                  {canInvite && user.invitation_pending ? (
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => void onResendInvitation(user)}
                    >
                      <Mail />
                      Resend invitation
                    </Button>
                  ) : null}
                  {canDelete ? (
                    <DeleteButton
                      title={`Delete ${user.name}?`}
                      description="This removes the user's account."
                      onConfirm={() => onDelete(user.username)}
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
