import { useState, type SubmitEvent, type ReactNode } from "react";
import { DialogField, FormDialog } from "@/components/common/form-dialog";
import { Input } from "@/components/ui/input";
import { useSaveAction } from "@/hooks/use-save-action";
import { usersApi, type User } from "@/lib/api";

interface UserCreateDialogProps {
  token: string;
  trigger: ReactNode;
  onSaved: (user: User) => void;
}

/**
 * Dialog for an administrator to add an account. The new user gets the
 * default role and an invitation to set their own password; roles are changed
 * afterwards from the users table.
 */
export function UserCreateDialog({
  token,
  trigger,
  onSaved,
}: UserCreateDialogProps) {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const { pending, run: save } = useSaveAction();
  const valid = name.trim().length > 0 && email.trim().length > 0;

  function handleOpenChange(next: boolean) {
    if (next) {
      setName("");
      setEmail("");
    }
    setOpen(next);
  }

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    await save(
      () =>
        usersApi.create(token, {
          name: name.trim(),
          email: email.trim(),
        }),
      "User created",
      (user) => {
        setOpen(false);
        onSaved(user);
      },
    );
  }

  return (
    <FormDialog
      open={open}
      onOpenChange={handleOpenChange}
      trigger={trigger}
      title="New user"
      description="They get an email with a link to set their password. Assign roles from the users table afterwards."
      submitLabel="Create user"
      submitDisabled={pending || !valid}
      onSubmit={(event) => void handleSubmit(event)}
    >
      <DialogField id="new-user-name" label="Name">
        <Input
          id="new-user-name"
          required
          maxLength={255}
          value={name}
          onChange={(event) => {
            setName(event.target.value);
          }}
        />
      </DialogField>
      <DialogField id="new-user-email" label="Email">
        <Input
          id="new-user-email"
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
