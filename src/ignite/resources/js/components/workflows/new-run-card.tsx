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
import type { ModelCatalog } from "@/lib/api";

export const DEFAULT_MODEL = "__default__";

const MAX_PROMPT = 4000;

const EXAMPLES = [
  "Summarise the open threads in the support channel.",
  "Draft a friendly reply to a customer asking for a refund.",
  "List the three most common questions asked this week.",
];

export interface WorkflowDraft {
  prompt: string;
  model: string;
}

interface NewRunCardProps {
  models: ApiResource<ModelCatalog>;
  submitting: boolean;
  onSubmit: (draft: WorkflowDraft) => Promise<void>;
}

/**
 * Card with the form for queueing a workflow run: a prompt, a model choice,
 * and a submit button. The chosen values are passed to onSubmit.
 */
export function NewRunCard({ models, submitting, onSubmit }: NewRunCardProps) {
  const [prompt, setPrompt] = useState("");
  const [model, setModel] = useState(DEFAULT_MODEL);

  function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    void onSubmit({ prompt, model });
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
