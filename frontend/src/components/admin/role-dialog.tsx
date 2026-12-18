import { useState, type SubmitEvent, type ReactNode } from "react";
import { DialogField, FormDialog } from "@/components/common/form-dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useSaveAction } from "@/hooks/use-save-action";
import { rolesApi, type Role } from "@/lib/api";
import { namedInput } from "@/lib/named-input";

interface RoleDialogProps {
  token: string;
  role?: Role;
  trigger: ReactNode;
  onSaved: (role: Role) => void;
}

/**
 * Dialog for creating a role, or editing one when role is given. The saved
 * role is passed to onSaved.
 */
export function RoleDialog({ token, role, trigger, onSaved }: RoleDialogProps) {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const { pending, run: save } = useSaveAction();

  function handleOpenChange(next: boolean) {
    if (next) {
      setName(role?.name ?? "");
      setDescription(role?.description ?? "");
    }
    setOpen(next);
  }

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = namedInput(name, description);
    await save(
      () =>
        role
          ? rolesApi.update(token, role.id, input)
          : rolesApi.create(token, input),
      role ? "Role updated" : "Role created",
      (saved) => {
        setOpen(false);
        onSaved(saved);
      },
    );
  }

  return (
    <FormDialog
      open={open}
      onOpenChange={handleOpenChange}
      trigger={trigger}
      title={role ? "Edit role" : "New role"}
      description={
        role
          ? "Change the name or description. Permissions are set on the role page."
          : "Roles bundle permissions. Assign permissions on the role page."
      }
      submitLabel={role ? "Save role" : "Create role"}
      submitDisabled={pending || !name.trim()}
      onSubmit={(event) => void handleSubmit(event)}
    >
      <DialogField id="role-name" label="Name">
        <Input
          id="role-name"
          required
          maxLength={255}
          value={name}
          onChange={(event) => {
            setName(event.target.value);
          }}
        />
      </DialogField>
      <DialogField id="role-description" label="Description">
        <Textarea
          id="role-description"
          rows={3}
          value={description}
          onChange={(event) => {
            setDescription(event.target.value);
          }}
        />
      </DialogField>
    </FormDialog>
  );
}
