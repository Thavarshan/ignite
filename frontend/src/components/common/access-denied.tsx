import { ShieldAlert } from "lucide-react";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";

/**
 * Empty state shown when the signed-in user lacks the permission a page needs.
 */
export function AccessDenied() {
  return (
    <Empty className="border">
      <EmptyHeader>
        <EmptyMedia variant="icon">
          <ShieldAlert />
        </EmptyMedia>
        <EmptyTitle>You do not have access to this page</EmptyTitle>
        <EmptyDescription>
          Ask an administrator to grant the permission this page needs.
        </EmptyDescription>
      </EmptyHeader>
    </Empty>
  );
}
