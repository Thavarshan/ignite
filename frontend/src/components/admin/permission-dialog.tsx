import { useState, type SubmitEvent, type ReactNode } from "react";
import { DialogField, FormDialog } from "@/components/common/form-dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { useApiResource } from "@/hooks/use-api-resource";
import { useSaveAction } from "@/hooks/use-save-action";
import { permissionsApi, type Permission } from "@/lib/api";
import { namedInput } from "@/lib/named-input";

interface PermissionDialogProps {
  token: string;
  permission?: Permission;
  trigger: ReactNode;
  onSaved: (permission: Permission) => void;
}

const ACTION_LABELS = new Map([
  ["read", "Read"],
  ["create", "Create"],
  ["update", "Edit"],
  ["delete", "Delete"],
]);

/**
 * Dialog for creating a permission, or editing one when permission is given.
 * A permission is a resource and an action chosen from the lists the API
 * offers, so its name can never be typed by hand. The saved permission is
 * passed to onSaved.
 */
export function PermissionDialog({
  token,
  permission,
  trigger,
  onSaved,
}: PermissionDialogProps) {
  const [open, setOpen] = useState(false);
  const [resource, setResource] = useState("");
  const [action, setAction] = useState("");
  const [description, setDescription] = useState("");
  const { pending, run: save } = useSaveAction();
  const options = useApiResource(open ? "permission-options" : null, () =>
    permissionsApi.options(token),
  );
  const name = resource && action ? `${resource}:${action}` : "";

  function handleOpenChange(next: boolean) {
    if (next) {
      const [currentResource = "", currentAction = ""] =
        permission?.name.split(":") ?? [];
      setResource(currentResource);
      setAction(currentAction);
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
      description="Choose a resource and what can be done with it."
      submitLabel={permission ? "Save permission" : "Create permission"}
      submitDisabled={pending || !name}
      onSubmit={(event) => void handleSubmit(event)}
    >
      <DialogField id="permission-resource" label="Resource">
        <Select value={resource} onValueChange={setResource}>
          <SelectTrigger id="permission-resource" className="w-full">
            <SelectValue placeholder="Choose a resource" />
          </SelectTrigger>
          <SelectContent>
            {options.data?.resources.map((item) => (
              <SelectItem key={item} value={item}>
                {item}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </DialogField>
      <DialogField id="permission-action" label="Action">
        <Select value={action} onValueChange={setAction}>
          <SelectTrigger id="permission-action" className="w-full">
            <SelectValue placeholder="Choose an action" />
          </SelectTrigger>
          <SelectContent>
            {options.data?.actions.map((item) => (
              <SelectItem key={item} value={item}>
                {ACTION_LABELS.get(item) ?? item}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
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
