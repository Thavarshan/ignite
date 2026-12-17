import { useState } from "react";
import { Loader2, Trash2 } from "lucide-react";
import { FormAlert } from "@/components/auth/form-alert";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useAuth } from "@/contexts/auth-context";
import { describeFormError } from "@/lib/form-errors";

/**
 * Danger-zone card that deletes the signed-in user's account after a second
 * confirmation.
 */
export function DeleteAccountCard() {
  const { deleteAccount } = useAuth();

  const [confirmingDelete, setConfirmingDelete] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);

  async function handleDeleteConfirm() {
    setDeleting(true);
    setDeleteError(null);
    try {
      await deleteAccount();
    } catch (error) {
      const described = describeFormError(error);
      setDeleteError(
        described.message ?? "Unable to delete your account. Try again.",
      );
      setDeleting(false);
    }
  }

  return (
    <Card className="ring-destructive/30">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-destructive">
          <Trash2 className="size-4" />
          Danger zone
        </CardTitle>
        <CardDescription>
          Deleting your account permanently removes your user record and revokes
          all tokens.
        </CardDescription>
      </CardHeader>
      <CardFooter className="flex flex-wrap gap-3">
        {confirmingDelete ? (
          <div className="w-full space-y-3">
            <FormAlert message="This permanently deletes your account and revokes all tokens. This action cannot be undone." />
            {deleteError ? <FormAlert message={deleteError} /> : null}
            <div className="flex flex-wrap gap-2">
              <Button
                type="button"
                variant="destructive"
                onClick={() => void handleDeleteConfirm()}
                disabled={deleting}
              >
                {deleting ? <Loader2 className="animate-spin" /> : <Trash2 />}
                {deleting ? "Deleting..." : "Delete account permanently"}
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => {
                  setConfirmingDelete(false);
                  setDeleteError(null);
                }}
                disabled={deleting}
              >
                Cancel
              </Button>
            </div>
          </div>
        ) : (
          <Button
            type="button"
            variant="destructive"
            onClick={() => {
              setConfirmingDelete(true);
            }}
          >
            <Trash2 />
            Delete account
          </Button>
        )}
      </CardFooter>
    </Card>
  );
}
