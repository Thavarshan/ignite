import { useState, type ReactNode } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { rolesApi, usersApi, type Role, type User } from "@/lib/api";
import { errorMessage } from "@/lib/errors";

interface UserRolesDialogProps {
  token: string;
  user: User;
  trigger: ReactNode;
  onSaved: () => void;
}

/**
 * Dialog for choosing which roles a user has. Roles load each time the dialog
 * opens, and saving replaces the user's roles with the checked ones.
 */
export function UserRolesDialog({
  token,
  user,
  trigger,
  onSaved,
}: UserRolesDialogProps) {
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [pending, setPending] = useState(false);
  const [roles, setRoles] = useState<Role[]>([]);
  const [selected, setSelected] = useState<Set<number>>(new Set());

  async function handleOpenChange(next: boolean) {
    setOpen(next);
    if (!next) {
      return;
    }
    setLoading(true);
    try {
      const [available, assigned] = await Promise.all([
        rolesApi.list(token, { limit: 100 }),
        usersApi.roles(token, user.username),
      ]);
      setRoles(available.data);
      setSelected(new Set(assigned.data.map((role) => role.id)));
    } catch (error) {
      toast.error(errorMessage(error));
      setOpen(false);
    } finally {
      setLoading(false);
    }
  }

  function toggle(roleId: number, checked: boolean) {
    setSelected((current) => {
      const next = new Set(current);
      if (checked) {
        next.add(roleId);
      } else {
        next.delete(roleId);
      }
      return next;
    });
  }

  async function handleSave() {
    setPending(true);
    try {
      await usersApi.syncRoles(token, user.username, [...selected]);
      toast.success(`Roles updated for ${user.name}`);
      setOpen(false);
      onSaved();
    } catch (error) {
      toast.error(errorMessage(error));
    } finally {
      setPending(false);
    }
  }

  return (
    <Dialog open={open} onOpenChange={(next) => void handleOpenChange(next)}>
      <DialogTrigger asChild>{trigger}</DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Roles for {user.name}</DialogTitle>
          <DialogDescription>
            Roles grant the permissions they bundle. Changes apply to the next
            request.
          </DialogDescription>
        </DialogHeader>
        <div className="space-y-3">
          {loading ? (
            <>
              <Skeleton className="h-6 w-full" />
              <Skeleton className="h-6 w-2/3" />
            </>
          ) : (
            roles.map((role) => (
              <div key={role.id} className="flex items-start gap-3">
                <Checkbox
                  id={`role-${role.id}`}
                  checked={selected.has(role.id)}
                  onCheckedChange={(value) => {
                    toggle(role.id, value === true);
                  }}
                />
                <div className="grid gap-0.5">
                  <Label htmlFor={`role-${role.id}`}>{role.name}</Label>
                  {role.description ? (
                    <span className="text-xs text-muted-foreground">
                      {role.description}
                    </span>
                  ) : null}
                </div>
              </div>
            ))
          )}
        </div>
        <DialogFooter>
          <DialogClose asChild>
            <Button type="button" variant="outline">
              Cancel
            </Button>
          </DialogClose>
          <Button
            type="button"
            disabled={loading || pending}
            onClick={() => void handleSave()}
          >
            Save roles
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
