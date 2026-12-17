import { ShieldCheck } from "lucide-react";
import { UserRolesDialog } from "@/components/admin/user-roles-dialog";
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
  onSaved: () => void;
}

/**
 * Bordered table of users with name, email, join date, and a roles button on
 * each row when canUpdate is true.
 */
export function UsersTable({
  users,
  token,
  canUpdate,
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
                <p className="font-medium">{user.name}</p>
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
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
