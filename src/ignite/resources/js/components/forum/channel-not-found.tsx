import Link from "@/lib/link";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyTitle,
} from "@/components/ui/empty";
import { AppShell } from "@/components/layout/app-shell";

/**
 * Page body shown when the requested channel does not exist, with a link back
 * to the list of channels.
 */
export function ChannelNotFound() {
  return (
    <AppShell title="Channel not found">
      <Empty className="border">
        <EmptyHeader>
          <EmptyTitle>We could not find that channel</EmptyTitle>
          <EmptyDescription>
            It may have been renamed or removed.{" "}
            <Link href="/dashboard" className="underline">
              Browse all channels
            </Link>
          </EmptyDescription>
        </EmptyHeader>
      </Empty>
    </AppShell>
  );
}
