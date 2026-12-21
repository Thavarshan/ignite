import { useState, type SubmitEvent, type ReactNode } from "react";
import { DialogField, FormDialog } from "@/components/common/form-dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useSaveAction } from "@/hooks/use-save-action";
import { threadsApi, type Thread } from "@/lib/api";

interface ThreadDialogProps {
  token: string;
  channelSlug: string;
  thread?: Thread;
  trigger: ReactNode;
  onSaved: (thread: Thread) => void;
}

/**
 * Dialog for starting a thread in a channel. When thread is passed, it edits
 * that thread instead. The saved thread is passed to onSaved.
 */
export function ThreadDialog({
  token,
  channelSlug,
  thread,
  trigger,
  onSaved,
}: ThreadDialogProps) {
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");
  const { pending, run: save } = useSaveAction();

  function handleOpenChange(next: boolean) {
    setOpen(next);
    if (next) {
      setTitle(thread?.title ?? "");
      setBody(thread?.body ?? "");
    }
  }

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = { title: title.trim(), body: body.trim() };
    await save(
      () =>
        thread
          ? threadsApi.update(token, thread.slug, input)
          : threadsApi.create(token, channelSlug, input),
      thread ? "Thread updated" : "Thread started",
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
      title={thread ? "Edit thread" : "Start a thread"}
      description="Give the conversation a clear title and say what you need."
      submitLabel={thread ? "Save changes" : "Post thread"}
      submitDisabled={pending || !title.trim() || !body.trim()}
      contentClassName="sm:max-w-xl"
      onSubmit={(event) => void handleSubmit(event)}
    >
      <DialogField id="thread-title" label="Title">
        <Input
          id="thread-title"
          required
          maxLength={255}
          value={title}
          onChange={(event) => {
            setTitle(event.target.value);
          }}
        />
      </DialogField>
      <DialogField id="thread-body" label="Message">
        <Textarea
          id="thread-body"
          required
          rows={6}
          maxLength={10000}
          value={body}
          onChange={(event) => {
            setBody(event.target.value);
          }}
        />
      </DialogField>
    </FormDialog>
  );
}
