import { useState, type SubmitEvent } from "react";
import { Bot, Loader2 } from "lucide-react";
import { LoadError } from "@/components/common/load-error";
import { Button } from "@/components/ui/button";
import { Kbd } from "@/components/ui/kbd";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Skeleton } from "@/components/ui/skeleton";
import { Textarea } from "@/components/ui/textarea";
import type { ApiResource } from "@/hooks/use-api-resource";
import type { ModelCatalog, Ticket, WorkflowPurpose } from "@/lib/api";
import type { Collection } from "@/lib/api/types";

export const DEFAULT_MODEL = "__default__";

const MAX_PROMPT = 4000;

const PURPOSES: { value: WorkflowPurpose; label: string }[] = [
  { value: "prompt", label: "General prompt" },
  { value: "classify", label: "Classify" },
  { value: "draft_reply", label: "Draft reply" },
  { value: "summarize", label: "Summarize" },
  { value: "retrieve_answer", label: "Retrieve answer" },
  { value: "agent_task", label: "Agent task" },
];

const EXAMPLES = [
  "Summarise the open threads in the support channel.",
  "Draft a friendly reply to a customer asking for a refund.",
  "List the three most common questions asked this week.",
];

export interface WorkflowDraft {
  prompt: string;
  model: string;
  ticketId?: number;
  purpose?: WorkflowPurpose;
  inputData?: Record<string, unknown>;
  promptVersion?: string;
}

interface NewRunCardProps {
  models: ApiResource<ModelCatalog>;
  tickets?: ApiResource<Collection<Ticket>>;
  submitting: boolean;
  onSubmit: (draft: WorkflowDraft) => Promise<void>;
}

/**
 * Card with the form for queueing a workflow run: a prompt, a model choice,
 * and a submit button. The chosen values are passed to onSubmit.
 */
export function NewRunCard({
  models,
  tickets,
  submitting,
  onSubmit,
}: NewRunCardProps) {
  const [prompt, setPrompt] = useState("");
  const [model, setModel] = useState(DEFAULT_MODEL);
  const [ticketId, setTicketId] = useState("");
  const [purpose, setPurpose] = useState<WorkflowPurpose>("prompt");
  const [inputData, setInputData] = useState("");
  const [promptVersion, setPromptVersion] = useState("1");
  const [contextError, setContextError] = useState<string | null>(null);

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    const parsedContext = parseContextInput(inputData);
    if (parsedContext.error) {
      setContextError(parsedContext.error);
      return;
    }
    setContextError(null);
    void onSubmit(
      createWorkflowDraft({
        prompt,
        model,
        ticketId,
        purpose,
        inputData: parsedContext.inputData,
        promptVersion,
      }),
    );
  }

  return (
    <Card className="lg:col-span-3">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base">
          <Bot className="size-4" />
          New run
        </CardTitle>
        <CardDescription>
          Each submission carries its own idempotency key, so a retried request
          never starts a second run.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <Label htmlFor="prompt">Prompt</Label>
            <Textarea
              id="prompt"
              required
              rows={6}
              maxLength={MAX_PROMPT}
              placeholder="Summarise the open threads in the support channel."
              value={prompt}
              onChange={(event) => {
                setPrompt(event.target.value);
              }}
              onKeyDown={(event) => {
                if (
                  event.key === "Enter" &&
                  (event.metaKey || event.ctrlKey) &&
                  prompt.trim() &&
                  !submitting
                ) {
                  event.currentTarget.form?.requestSubmit();
                }
              }}
            />
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs text-muted-foreground">Try:</span>
                {EXAMPLES.map((example) => (
                  <Button
                    key={example}
                    type="button"
                    variant="outline"
                    size="xs"
                    className="max-w-56 truncate font-normal"
                    onClick={() => {
                      setPrompt(example);
                    }}
                  >
                    {example}
                  </Button>
                ))}
              </div>
              <p className="text-xs text-muted-foreground">
                {prompt.length}/{MAX_PROMPT}
              </p>
            </div>
          </div>
          <div className="space-y-2">
            <Label htmlFor="model">Model</Label>
            <ModelSelect models={models} value={model} onChange={setModel} />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-2">
              <Label htmlFor="workflow-purpose">Workflow purpose</Label>
              <Select
                value={purpose}
                onValueChange={(value) => {
                  setPurpose(value as WorkflowPurpose);
                }}
              >
                <SelectTrigger id="workflow-purpose" className="w-full">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  {PURPOSES.map((option) => (
                    <SelectItem key={option.value} value={option.value}>
                      {option.label}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-2">
              <Label htmlFor="workflow-prompt-version">Prompt version</Label>
              <Input
                id="workflow-prompt-version"
                value={promptVersion}
                maxLength={64}
                onChange={(event) => {
                  setPromptVersion(event.target.value);
                }}
              />
            </div>
          </div>
          <StructuredContextField
            value={inputData}
            error={contextError}
            onChange={(value) => {
              setInputData(value);
              setContextError(null);
            }}
          />
          <TicketLinkField
            tickets={tickets}
            ticketId={ticketId}
            onTicketIdChange={setTicketId}
          />
          <div className="flex items-center justify-between gap-3">
            <p className="text-xs text-muted-foreground">
              <Kbd>⌘</Kbd> <Kbd>Enter</Kbd> to run
            </p>
            <Button type="submit" disabled={submitting || !prompt.trim()}>
              {submitting ? <Loader2 className="animate-spin" /> : null}
              Run workflow
            </Button>
          </div>
        </form>
      </CardContent>
    </Card>
  );
}

function parseContextInput(input: string): {
  inputData?: Record<string, unknown>;
  error?: string;
} {
  if (!input.trim()) return {};
  try {
    const parsed: unknown = JSON.parse(input);
    if (
      typeof parsed !== "object" ||
      parsed === null ||
      Array.isArray(parsed)
    ) {
      return { error: "Structured context must be a JSON object." };
    }
    return { inputData: parsed as Record<string, unknown> };
  } catch {
    return { error: "Enter valid JSON for structured context." };
  }
}

function createWorkflowDraft({
  prompt,
  model,
  ticketId,
  purpose,
  inputData,
  promptVersion,
}: {
  prompt: string;
  model: string;
  ticketId: string;
  purpose: WorkflowPurpose;
  inputData?: Record<string, unknown>;
  promptVersion: string;
}): WorkflowDraft {
  const version = promptVersion.trim();
  return {
    prompt,
    model,
    ...(ticketId ? { ticketId: Number(ticketId) } : {}),
    ...(purpose !== "prompt" ? { purpose } : {}),
    ...(inputData ? { inputData } : {}),
    ...(version && version !== "1" ? { promptVersion: version } : {}),
  };
}

function StructuredContextField({
  value,
  error,
  onChange,
}: {
  value: string;
  error: string | null;
  onChange: (value: string) => void;
}) {
  const helpId = error ? "workflow-context-error" : "workflow-context-help";
  return (
    <div className="space-y-2">
      <Label htmlFor="workflow-context">Structured context (JSON)</Label>
      <Textarea
        id="workflow-context"
        rows={4}
        value={value}
        onChange={(event) => {
          onChange(event.target.value);
        }}
        placeholder={'{\n  "source": "manual"\n}'}
        aria-invalid={Boolean(error)}
        aria-describedby={helpId}
      />
      <p
        id={helpId}
        className={
          error ? "text-xs text-destructive" : "text-xs text-muted-foreground"
        }
        role={error ? "alert" : undefined}
      >
        {error ??
          "Stored as redacted run metadata; the current workflow sends only the prompt to the model."}
      </p>
    </div>
  );
}

function TicketLinkField({
  tickets,
  ticketId,
  onTicketIdChange,
}: {
  tickets?: ApiResource<Collection<Ticket>>;
  ticketId: string;
  onTicketIdChange: (value: string) => void;
}) {
  if (tickets?.error) {
    return <LoadError error={tickets.error} onRetry={tickets.reload} />;
  }
  if (!tickets?.data) return null;

  return (
    <div className="space-y-2">
      <Label htmlFor="workflow-ticket">Link to a visible ticket</Label>
      <Select
        value={ticketId || "none"}
        onValueChange={(value) => {
          onTicketIdChange(value === "none" ? "" : value);
        }}
      >
        <SelectTrigger id="workflow-ticket" className="w-full">
          <SelectValue placeholder="No ticket linked" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="none">No ticket linked</SelectItem>
          {tickets.data.data.map((ticket) => (
            <SelectItem key={ticket.id} value={String(ticket.id)}>
              #{ticket.number} · {ticket.title}
            </SelectItem>
          ))}
        </SelectContent>
      </Select>
      <p className="text-xs text-muted-foreground">
        Linking a ticket adds this run to its AI history. Only your prompt is
        sent to the model.
      </p>
    </div>
  );
}

interface ModelSelectProps {
  models: ApiResource<ModelCatalog>;
  value: string;
  onChange: (value: string) => void;
}

function ModelSelect({ models, value, onChange }: ModelSelectProps) {
  const catalog = models.data;

  if (models.error) {
    return <LoadError error={models.error} onRetry={models.reload} />;
  }
  if (models.loading && !catalog) {
    return <Skeleton className="h-9 w-full" />;
  }

  return (
    <Select value={value} onValueChange={onChange}>
      <SelectTrigger id="model" className="w-full">
        <SelectValue placeholder="Model" />
      </SelectTrigger>
      <SelectContent>
        <SelectItem value={DEFAULT_MODEL}>
          Default
          {catalog?.default ? ` (${catalog.default})` : ""}
        </SelectItem>
        {catalog?.data.map((entry) => (
          <SelectItem key={entry.id} value={entry.id}>
            {entry.name}
          </SelectItem>
        ))}
      </SelectContent>
    </Select>
  );
}
