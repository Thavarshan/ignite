import { Trash2 } from "lucide-react";
import { ConfirmDialog } from "@/components/common/confirm-dialog";
import { Hint } from "@/components/common/hint";
import { Button } from "@/components/ui/button";

interface DeleteButtonProps {
  title: string;
  description: string;
  onConfirm: () => Promise<void>;
}

/**
 * Ghost delete button in a table row. Pressing it opens a confirmation dialog
 * before onConfirm runs.
 */
export function DeleteButton({
  title,
  description,
  onConfirm,
}: DeleteButtonProps) {
  return (
    <ConfirmDialog
      title={title}
      description={description}
      onConfirm={onConfirm}
      trigger={
        <Hint label="This asks for confirmation first">
          <Button variant="ghost" size="sm" className="text-destructive">
            <Trash2 />
            Delete
          </Button>
        </Hint>
      }
    />
  );
}
