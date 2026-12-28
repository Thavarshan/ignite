import { useState, type ReactNode, type SubmitEvent } from "react";
import { DialogField, FormDialog } from "@/components/common/form-dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useSaveAction } from "@/hooks/use-save-action";
import { ticketsApi, type Ticket } from "@/lib/api";

interface CreateTicketDialogProps {
  token: string;
  trigger: ReactNode;
  onSaved: (ticket: Ticket) => void;
}

/**
 * Dialog for opening a support request with its first customer-visible reply.
 */
export function CreateTicketDialog({
  token,
  trigger,
  onSaved,
}: CreateTicketDialogProps) {
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("");
  const [body, setBody] = useState("");
  const { pending, run: save } = useSaveAction();

  function handleOpenChange(next: boolean) {
    setOpen(next);
    if (next) {
      setTitle("");
      setCategory("");
      setBody("");
    }
  }

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    void save(
      () =>
        ticketsApi.create(token, {
          title: title.trim(),
          body: body.trim(),
          category: category.trim() || null,
        }),
      "Support ticket created",
      (ticket) => {
        setOpen(false);
        onSaved(ticket);
      },
    );
  }

  return (
    <FormDialog
      open={open}
      onOpenChange={handleOpenChange}
      trigger={trigger}
      title="Open a support ticket"
      description="Describe what you need help with. A support agent will reply here."
      submitLabel="Create ticket"
      submitDisabled={pending || !title.trim() || !body.trim()}
      onSubmit={handleSubmit}
    >
      <DialogField id="ticket-title" label="Subject">
        <Input
          id="ticket-title"
          value={title}
          onChange={(event) => {
            setTitle(event.currentTarget.value);
          }}
          maxLength={255}
          required
          autoFocus
        />
      </DialogField>
      <DialogField id="ticket-category" label="Category (optional)">
        <Input
          id="ticket-category"
          value={category}
          onChange={(event) => {
            setCategory(event.currentTarget.value);
          }}
          maxLength={100}
        />
      </DialogField>
      <DialogField id="ticket-message" label="Message">
        <Textarea
          id="ticket-message"
          value={body}
          onChange={(event) => {
            setBody(event.currentTarget.value);
          }}
          maxLength={10000}
          required
          rows={5}
        />
      </DialogField>
    </FormDialog>
  );
}
