import { CalendarDays, Mail, ShieldCheck } from "lucide-react";
import { CopyButton } from "@/components/common/copy-button";
import { Hint } from "@/components/common/hint";
import { RelativeTime } from "@/components/common/relative-time";
import { UserAvatar } from "@/components/common/user-avatar";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import { useAuth } from "@/contexts/auth-context";
import type { User } from "@/lib/api";

/**
 * Card at the top of the account page: who the user is signed in as, with
 * their username and email (each with a copy button), when they joined, and
 * the roles they hold.
 */
export function AccountSummary({ user }: { user: User }) {
  const { roles } = useAuth();

  return (
    <Card>
      <CardContent className="flex flex-wrap items-center gap-6 pt-6">
        <UserAvatar name={user.name} className="size-16 text-lg" />
        <div className="min-w-0 flex-1 space-y-2">
          <div>
            <p className="text-xl font-semibold tracking-tight">{user.name}</p>
            <p className="flex items-center gap-1 text-sm text-muted-foreground">
              @{user.username}
              <CopyButton value={user.username} label="Copy username" />
            </p>
          </div>
          <dl className="flex flex-wrap gap-x-6 gap-y-1 text-sm text-muted-foreground">
            <div className="flex items-center gap-1.5">
              <dt className="sr-only">Email</dt>
              <Mail className="size-4" />
              <dd className="flex items-center gap-1">
                {user.email}
                <CopyButton value={user.email} label="Copy email" />
              </dd>
            </div>
            <div className="flex items-center gap-1.5">
              <dt className="sr-only">Joined</dt>
              <CalendarDays className="size-4" />
              <dd>
                Joined <RelativeTime value={user.created_at} />
              </dd>
            </div>
          </dl>
        </div>
        {roles.length > 0 ? (
          <div className="flex flex-wrap items-center gap-2">
            <ShieldCheck className="size-4 text-muted-foreground" />
            {roles.map((role) => (
              <Hint key={role} label="A role you hold">
                <Badge variant="secondary" className="capitalize">
                  {role}
                </Badge>
              </Hint>
            ))}
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}
