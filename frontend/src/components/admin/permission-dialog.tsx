import { useState, type SubmitEvent, type ReactNode } from "react";
import { DialogField, FormDialog } from "@/components/common/form-dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useSaveAction } from "@/hooks/use-save-action";
import { permissionsApi, type Permission } from "@/lib/api";
import { namedInput } from "@/lib/named-input";

interface PermissionDialogProps {
  token: string;
  permission?: Permission;
  trigger: ReactNode;
  onSaved: (permission: Permission) => void;
}

const PERMISSION_NAME = /^[a-z_]+:[a-z_]+$/;

/**
 * Dialog for creating a permission, or editing one when permission is given.
 * The name must look like 'resource:action', and the saved permission is passed
 * to onSaved.
 */
export function PermissionDialog({
  token,
  permission,
  trigger,
  onSaved,
}: PermissionDialogProps) {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const { pending, run: save } = useSaveAction();
  const valid = PERMISSION_NAME.test(name.trim());

  function handleOpenChange(next: boolean) {
    if (next) {
      setName(permission?.name ?? "");
      setDescription(permission?.description ?? "");
    }
    setOpen(next);
  }

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = namedInput(name, description);
    await save(
      () =>
        permission
          ? permissionsApi.update(token, permission.id, input)
          : permissionsApi.create(token, input),
      permission ? "Permission updated" : "Permission created",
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
      title={permission ? "Edit permission" : "New permission"}
      description="Use the form resource:action, such as threads:create."
      submitLabel={permission ? "Save permission" : "Create permission"}
      submitDisabled={pending || !valid}
      onSubmit={(event) => void handleSubmit(event)}
    >
      <DialogField id="permission-name" label="Name">
        <Input
          id="permission-name"
          required
          placeholder="threads:create"
          value={name}
          onChange={(event) => {
            setName(event.target.value);
          }}
          aria-invalid={name.length > 0 && !valid}
        />
        {name.length > 0 && !valid ? (
          <p className="text-xs text-destructive">
            Use lowercase letters and underscores on both sides of the colon.
          </p>
        ) : null}
      </DialogField>
      <DialogField id="permission-description" label="Description">
        <Textarea
          id="permission-description"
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
