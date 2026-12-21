import { CalendarDays } from "lucide-react";
import { CopyButton } from "@/components/common/copy-button";
import { RelativeTime } from "@/components/common/relative-time";
import { UserAvatar } from "@/components/common/user-avatar";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";
import type { User } from "@/lib/api";

interface ProfileSummaryProps {
  profile: Pick<User, "name" | "username" | "created_at">;
  isSelf: boolean;
}

/**
 * Card with a user's avatar, name, username (with a copy button) and when
 * they joined. A "You" badge shows when the profile is the signed-in user's.
 */
export function ProfileSummary({ profile, isSelf }: ProfileSummaryProps) {
  return (
    <Card className="max-w-xl">
      <CardContent className="flex items-center gap-4 pt-6">
        <UserAvatar name={profile.name} className="size-14" />
        <div className="space-y-1 leading-tight">
          <p className="flex items-center gap-2 font-medium">
            {profile.name}
            {isSelf ? <Badge variant="secondary">You</Badge> : null}
          </p>
          <p className="flex items-center gap-1 text-sm text-muted-foreground">
            @{profile.username}
            <CopyButton value={profile.username} label="Copy username" />
          </p>
          <p className="flex items-center gap-1.5 text-xs text-muted-foreground">
            <CalendarDays className="size-3.5" />
            Joined <RelativeTime value={profile.created_at} />
          </p>
        </div>
      </CardContent>
    </Card>
  );
}
