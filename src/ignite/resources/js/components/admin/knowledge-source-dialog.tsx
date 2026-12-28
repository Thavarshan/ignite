import { useState, type ReactNode, type SubmitEvent } from "react";
import { toast } from "sonner";
import { DialogField, FormDialog } from "@/components/common/form-dialog";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import { useSaveAction } from "@/hooks/use-save-action";
import { knowledgeApi, type KnowledgeSource } from "@/lib/api";
import type { KnowledgeSourceInput } from "@/lib/api/knowledge";

interface KnowledgeSourceDialogProps {
  token: string;
  source?: KnowledgeSource;
  onSaved: () => void;
  trigger: ReactNode;
}

/**
 * Create a knowledge source or edit its name, origin, or current text version.
 */
export function KnowledgeSourceDialog({
  token,
  source,
  onSaved,
  trigger,
}: KnowledgeSourceDialogProps) {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [content, setContent] = useState("");
  const [contentType, setContentType] = useState("text/markdown");
  const [originUri, setOriginUri] = useState("");
  const [sourceType, setSourceType] =
    useState<NonNullable<KnowledgeSourceInput["source_type"]>>("manual");
  const { pending, run: save } = useSaveAction();

  function handleOpenChange(next: boolean) {
    if (next) {
      setName(source?.name ?? "");
      setContent("");
      setContentType(source?.content_type ?? "text/markdown");
      setOriginUri(source?.origin_uri ?? "");
      setSourceType(source?.source_type ?? "manual");
    }
    setOpen(next);
  }

  async function handleFileChange(file: File | undefined) {
    if (!file) return;
    if (file.size > 1_000_000) {
      toast.error("Text files must be 1 MB or smaller.");
      return;
    }
    setName((current) => current || file.name);
    setOriginUri(file.name);
    setContentType(
      file.name.toLowerCase().endsWith(".md") ? "text/markdown" : "text/plain",
    );
    setContent(await file.text());
  }

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const input = buildSourceInput(
      source,
      name,
      sourceType,
      content,
      contentType,
      originUri,
    );
    await save(
      () => persistSource(token, source, input),
      source ? "Knowledge source updated" : "Knowledge source registered",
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
      title={source ? "Edit knowledge source" : "Register a knowledge source"}
      description={
        source
          ? "Update source metadata or save changed text as a new version."
          : "Register approved text or an explicit URL. URLs are not fetched until ingestion runs."
      }
      submitLabel={source ? "Save source" : "Register source"}
      submitDisabled={isSubmitDisabled(
        pending,
        name,
        source,
        sourceType,
        content,
        originUri,
      )}
      onSubmit={(event) => void handleSubmit(event)}
    >
      <SourceTypeField
        visible={!source}
        sourceType={sourceType}
        onChange={(next) => {
          setSourceType(next);
          setContent("");
        }}
      />
      <DialogField id="knowledge-source-name" label="Name">
        <Input
          id="knowledge-source-name"
          required
          maxLength={255}
          value={name}
          onChange={(event) => {
            setName(event.target.value);
          }}
        />
      </DialogField>
      <SourceUrlField
        visible={sourceType === "url"}
        originUri={originUri}
        onChange={setOriginUri}
      />
      <TextSourceFields
        source={source}
        sourceType={sourceType}
        content={content}
        onContentChange={setContent}
        onFileChange={handleFileChange}
      />
    </FormDialog>
  );
}

function buildSourceInput(
  source: KnowledgeSource | undefined,
  name: string,
  sourceType: KnowledgeSourceInput["source_type"],
  content: string,
  contentType: string,
  originUri: string,
): KnowledgeSourceInput {
  const input: KnowledgeSourceInput = { name: name.trim() };
  if (!source) input.source_type = sourceType;
  if (content) input.content = content;
  if (sourceType !== "url") input.content_type = contentType;
  if (sourceType === "url" || originUri.trim()) {
    input.origin_uri = originUri.trim() || null;
  }
  return input;
}

function persistSource(
  token: string,
  source: KnowledgeSource | undefined,
  input: KnowledgeSourceInput,
): Promise<KnowledgeSource> {
  return source
    ? knowledgeApi.updateSource(token, source.id, input)
    : knowledgeApi.createSource(token, input);
}

function isSubmitDisabled(
  pending: boolean,
  name: string,
  source: KnowledgeSource | undefined,
  sourceType: KnowledgeSourceInput["source_type"],
  content: string,
  originUri: string,
): boolean {
  return (
    pending ||
    !name.trim() ||
    (!source && sourceType === "manual" && !content.trim()) ||
    (sourceType === "url" && !originUri.trim())
  );
}

function SourceTypeField({
  visible,
  sourceType,
  onChange,
}: {
  visible: boolean;
  sourceType: NonNullable<KnowledgeSourceInput["source_type"]>;
  onChange: (
    sourceType: NonNullable<KnowledgeSourceInput["source_type"]>,
  ) => void;
}) {
  if (!visible) return null;
  return (
    <DialogField id="knowledge-source-type" label="Source type">
      <Select
        value={sourceType}
        onValueChange={(value) => {
          onChange(value as NonNullable<KnowledgeSourceInput["source_type"]>);
        }}
      >
        <SelectTrigger id="knowledge-source-type" className="w-full">
          <SelectValue />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="manual">Manual text / Markdown</SelectItem>
          <SelectItem value="upload">Text or Markdown file</SelectItem>
          <SelectItem value="url">Registered URL</SelectItem>
        </SelectContent>
      </Select>
    </DialogField>
  );
}

function SourceUrlField({
  visible,
  originUri,
  onChange,
}: {
  visible: boolean;
  originUri: string;
  onChange: (value: string) => void;
}) {
  if (!visible) return null;
  return (
    <DialogField id="knowledge-source-url" label="HTTP(S) URL">
      <Input
        id="knowledge-source-url"
        type="url"
        required
        maxLength={2048}
        placeholder="https://docs.example.com/support"
        value={originUri}
        onChange={(event) => {
          onChange(event.target.value);
        }}
      />
    </DialogField>
  );
}

function TextSourceFields({
  source,
  sourceType,
  content,
  onContentChange,
  onFileChange,
}: {
  source: KnowledgeSource | undefined;
  sourceType: KnowledgeSourceInput["source_type"];
  content: string;
  onContentChange: (value: string) => void;
  onFileChange: (file: File | undefined) => Promise<void>;
}) {
  const isText = sourceType === "manual" || sourceType === "upload";
  if (!isText) return null;
  return (
    <>
      {sourceType === "upload" ? (
        <DialogField id="knowledge-source-file" label="Text or Markdown file">
          <Input
            id="knowledge-source-file"
            type="file"
            accept=".txt,.md,.markdown,text/plain,text/markdown"
            onChange={(event) => {
              void onFileChange(event.target.files?.[0]);
            }}
          />
        </DialogField>
      ) : null}
      <DialogField
        id="knowledge-source-content"
        label={source ? "New text version (optional)" : "Content"}
      >
        <Textarea
          id="knowledge-source-content"
          required={!source && sourceType === "manual"}
          rows={8}
          maxLength={1_000_000}
          value={content}
          placeholder={
            source
              ? "Leave blank to keep the current content."
              : "Paste approved support content here."
          }
          onChange={(event) => {
            onContentChange(event.target.value);
          }}
        />
      </DialogField>
    </>
  );
}
