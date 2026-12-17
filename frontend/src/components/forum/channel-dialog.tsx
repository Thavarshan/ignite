import { useState, type SubmitEvent, type ReactNode } from "react";
import { DialogField, FormDialog } from "@/components/common/form-dialog";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useSaveAction } from "@/hooks/use-save-action";
import { channelsApi, type Channel } from "@/lib/api";

interface ChannelDialogProps {
  token: string;
  channel?: Channel;
  trigger: ReactNode;
  onSaved: (channel: Channel) => void;
}

/**
 * Dialog for creating a channel. When channel is passed, it edits that channel
 * instead. The saved channel is passed to onSaved.
 */
export function ChannelDialog({
  token,
  channel,
  trigger,
  onSaved,
}: ChannelDialogProps) {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const { pending, run: save } = useSaveAction();

  function handleOpenChange(next: boolean) {
    setOpen(next);
    if (next) {
      setName(channel?.name ?? "");
      setDescription(channel?.description ?? "");
    }
  }

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = {
      name: name.trim(),
      description: description.trim() || null,
    };
    await save(
      () =>
        channel
          ? channelsApi.update(token, channel.slug, input)
          : channelsApi.create(token, input),
      channel ? "Channel updated" : "Channel created",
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
      title={channel ? "Edit channel" : "New channel"}
      description="Channels group related threads. Only administrators manage them."
      submitLabel={channel ? "Save changes" : "Create channel"}
      submitDisabled={pending || !name.trim()}
      onSubmit={(event) => void handleSubmit(event)}
    >
      <DialogField id="channel-name" label="Name">
        <Input
          id="channel-name"
          required
          maxLength={255}
          value={name}
          onChange={(event) => {
            setName(event.target.value);
          }}
        />
      </DialogField>
      <DialogField id="channel-description" label="Description">
        <Textarea
          id="channel-description"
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
