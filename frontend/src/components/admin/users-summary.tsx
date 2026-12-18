import { Mail, Users } from "lucide-react";
import { StatCard } from "@/components/common/stat-card";
import type { User } from "@/lib/api";

/**
 * Two cards above the users table: how many users are on the page and how many
 * of them have not yet accepted their invitation.
 */
export function UsersSummary({ users }: { users: User[] }) {
  const pending = users.filter((user) => user.invitation_pending).length;

  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <StatCard
        icon={<Users />}
        label="Users on this page"
        value={users.length}
      />
      <StatCard
        icon={<Mail />}
        label="Invitations pending on this page"
        value={pending}
        detail={pending > 0 ? "Waiting to set a password" : undefined}
      />
    </div>
  );
}
