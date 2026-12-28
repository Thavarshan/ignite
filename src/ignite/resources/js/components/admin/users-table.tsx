import Link from "@/lib/link";
import { Mail, Pencil, ShieldCheck } from "lucide-react";
import { CopyButton } from "@/components/common/copy-button";
import { Hint } from "@/components/common/hint";
import { RelativeTime } from "@/components/common/relative-time";
import { UserAvatar } from "@/components/common/user-avatar";
import { Badge } from "@/components/ui/badge";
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

interface UsersTableProps {
  users: User[];
  token: string;
  canUpdate: boolean;
  canDelete: boolean;
  canInvite: boolean;
  canManageRoles: boolean;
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
  canManageRoles,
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
                <div className="flex items-center gap-3">
                  <UserAvatar name={user.name} className="size-9" />
                  <div className="min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <Link
                        href={`/users/${user.username}`}
                        className="font-medium hover:underline"
                      >
                        {user.name}
                      </Link>
                      {user.invitation_pending ? (
                        <Hint label="They have not chosen a password yet">
                          <Badge variant="outline" tabIndex={0}>
                            Invitation pending
                          </Badge>
                        </Hint>
                      ) : null}
                    </div>
                    <p className="text-xs text-muted-foreground">
                      @{user.username}
                    </p>
                    <p className="text-xs text-muted-foreground md:hidden">
                      {user.email}
                    </p>
                  </div>
                </div>
              </TableCell>
              <TableCell className="hidden text-muted-foreground md:table-cell">
                <span className="flex items-center gap-1">
                  {user.email}
                  <CopyButton value={user.email} label="Copy email" />
                </span>
              </TableCell>
              <TableCell className="hidden text-muted-foreground sm:table-cell">
                <RelativeTime value={user.created_at} />
              </TableCell>
              <TableCell className="text-right">
                <div className="flex justify-end gap-1">
                  {canUpdate ? (
                    <UserDialog
                      token={token}
                      user={user}
                      onSaved={onSaved}
                      trigger={
                        <Hint label="Change name or email">
                          <Button variant="ghost" size="sm">
                            <Pencil />
                            Edit
                          </Button>
                        </Hint>
                      }
                    />
                  ) : null}
                  {canManageRoles ? (
                    <UserRolesDialog
                      token={token}
                      user={user}
                      onSaved={onSaved}
                      trigger={
                        <Hint label="Choose which roles this user holds">
                          <Button variant="outline" size="sm">
                            <ShieldCheck />
                            Roles
                          </Button>
                        </Hint>
                      }
                    />
                  ) : null}
                  {canInvite && user.invitation_pending ? (
                    <Hint label={`Email a new link to ${user.email}`}>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => void onResendInvitation(user)}
                      >
                        <Mail />
                        Resend invitation
                      </Button>
                    </Hint>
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
