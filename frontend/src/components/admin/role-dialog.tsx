import { useState, type SubmitEvent, type ReactNode } from "react";
import { DialogField, FormDialog } from "@/components/common/form-dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useSaveAction } from "@/hooks/use-save-action";
import { rolesApi, type Role } from "@/lib/api";

interface RoleDialogProps {
  token: string;
  trigger: ReactNode;
  onSaved: (role: Role) => void;
}

/**
 * Dialog for creating a role. The new role is passed to onSaved after it is
 * saved.
 */
export function RoleDialog({ token, trigger, onSaved }: RoleDialogProps) {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const { pending, run: save } = useSaveAction();

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    await save(
      () =>
        rolesApi.create(token, {
          name: name.trim(),
          description: description.trim() || null,
        }),
      "Role created",
      (role) => {
        setOpen(false);
        setName("");
        setDescription("");
        onSaved(role);
      },
    );
  }

  return (
    <FormDialog
      open={open}
      onOpenChange={setOpen}
      trigger={trigger}
      title="New role"
      description="Roles bundle permissions. Assign permissions on the role page."
      submitLabel="Create role"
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
