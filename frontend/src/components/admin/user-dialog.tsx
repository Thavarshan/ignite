import { useState, type SubmitEvent, type ReactNode } from "react";
import { DialogField, FormDialog } from "@/components/common/form-dialog";
import { Input } from "@/components/ui/input";
import { useSaveAction } from "@/hooks/use-save-action";
import { usersApi, type User } from "@/lib/api";

interface UserDialogProps {
  token: string;
  user: User;
  trigger: ReactNode;
  onSaved: () => void;
}

/**
 * Dialog for an administrator to change another user's name and email. The
 * fields start from the user's current values each time the dialog opens.
 */
export function UserDialog({ token, user, trigger, onSaved }: UserDialogProps) {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const { pending, run: save } = useSaveAction();

  function handleOpenChange(next: boolean) {
    if (next) {
      setName(user.name);
      setEmail(user.email);
    }
    setOpen(next);
  }

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    await save(
      () =>
        usersApi.update(token, user.username, {
          name: name.trim(),
          email: email.trim(),
        }),
      `Updated ${user.username}`,
      () => {
        setOpen(false);
        onSaved();
      },
    );
  }

  return (
    <FormDialog
      open={open}
      onOpenChange={handleOpenChange}
      trigger={trigger}
      title={`Edit ${user.name}`}
      description="Change the name or email address on this account."
      submitLabel="Save user"
      submitDisabled={pending || !name.trim() || !email.trim()}
      onSubmit={(event) => void handleSubmit(event)}
    >
      <DialogField id="user-name" label="Name">
        <Input
          id="user-name"
          required
          maxLength={255}
          value={name}
          onChange={(event) => {
            setName(event.target.value);
          }}
        />
      </DialogField>
      <DialogField id="user-email" label="Email">
        <Input
          id="user-email"
          type="email"
          required
          maxLength={255}
          value={email}
          onChange={(event) => {
            setEmail(event.target.value);
          }}
        />
      </DialogField>
    </FormDialog>
  );
}
