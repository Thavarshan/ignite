import { useState, type SubmitEvent } from "react";
import {
  BookOpen,
  FileClock,
  Pencil,
  Plus,
  RefreshCw,
  Trash2,
} from "lucide-react";
import { toast } from "sonner";
import { KnowledgeSourceDialog } from "@/components/admin/knowledge-source-dialog";
import { PageLoader } from "@/components/auth/page-loader";
import { ListSkeleton } from "@/components/common/list-skeleton";
import { ResourceView } from "@/components/common/resource-view";
import { AppShell } from "@/components/layout/app-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import { useAuth } from "@/contexts/auth-context";
import { useApiResource } from "@/hooks/use-api-resource";
import { useRequireAuth } from "@/hooks/use-require-auth";
import { useSaveAction } from "@/hooks/use-save-action";
import {
  knowledgeApi,
  type KnowledgeDocument,
  type KnowledgeSource,
} from "@/lib/api";
import { errorMessage } from "@/lib/errors";

/**
 * Single-tenant knowledge base administration and source lifecycle UI.
 */
export default function AdminKnowledgePage() {
  const { status, token } = useRequireAuth();
  if (status !== "authenticated" || !token) {
    return <PageLoader label="Loading knowledge base..." />;
  }
  return <KnowledgeContent token={token} />;
}

function KnowledgeContent({ token }: { token: string }) {
  const { can } = useAuth();
  const allowed = can("knowledge_sources:read");
  const base = useApiResource(allowed ? `knowledge-base:${token}` : null, () =>
    knowledgeApi.base(token),
  );
  const sources = useApiResource(
    allowed ? `knowledge-sources:${token}` : null,
    () => knowledgeApi.sources(token),
  );

  return (
    <>
      <AppShell
        title="Knowledge base"
        description="Manage approved support content and inspect its source versions."
      >
        <ResourceView
          allowed={allowed}
          error={base.error ?? sources.error}
          loading={base.loading || sources.loading}
          loaded={Boolean(base.data && sources.data)}
          onRetry={() => {
            base.reload();
            sources.reload();
          }}
          skeleton={<ListSkeleton rows={2} rowClassName="h-28 w-full" />}
        >
          {base.data ? (
            <KnowledgeBaseSettings
              base={base.data}
              canUpdate={can("knowledge_bases:update")}
              token={token}
              onSaved={base.reload}
            />
          ) : null}
          <SourcesPanel
            allowed={allowed}
            token={token}
            sources={sources.data?.data ?? []}
            loading={sources.loading}
            error={sources.error}
            canCreate={can("knowledge_sources:create")}
            canUpdate={can("knowledge_sources:update")}
            canDelete={can("knowledge_sources:delete")}
            onRetry={sources.reload}
            onSaved={sources.reload}
          />
        </ResourceView>
      </AppShell>
    </>
  );
}

function KnowledgeBaseSettings({
  base,
  canUpdate,
  token,
  onSaved,
}: {
  base: { id: number; name: string; description: string | null };
  canUpdate: boolean;
  token: string;
  onSaved: () => void;
}) {
  const [name, setName] = useState<string | null>(null);
  const [description, setDescription] = useState<string | null>(null);
  const { pending, run: save } = useSaveAction();

  async function update(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    await save(
      () =>
        knowledgeApi.updateBase(token, {
          name: name ?? base.name,
          description: description ?? base.description,
        }),
      "Knowledge base updated",
      onSaved,
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Application knowledge</CardTitle>
        <CardDescription>
          Ignite uses one application-level collection. Access is controlled by
          knowledge-base and source permissions.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form
          className="grid gap-4 md:grid-cols-[1fr_2fr_auto]"
          onSubmit={(event) => void update(event)}
        >
          <label className="grid gap-1 text-sm font-medium">
            Name
            <Input
              required
              maxLength={160}
              disabled={!canUpdate}
              value={name ?? base.name}
              onChange={(event) => {
                setName(event.target.value);
              }}
            />
          </label>
          <label className="grid gap-1 text-sm font-medium">
            Description
            <Textarea
              rows={2}
              maxLength={4000}
              disabled={!canUpdate}
              value={description ?? base.description ?? ""}
              onChange={(event) => {
                setDescription(event.target.value);
              }}
            />
          </label>
          {canUpdate ? (
            <div className="flex items-end">
              <Button type="submit" disabled={pending}>
                Save
              </Button>
            </div>
          ) : null}
        </form>
      </CardContent>
    </Card>
  );
}

function SourcesPanel({
  allowed,
  token,
  sources,
  loading,
  error,
  canCreate,
  canUpdate,
  canDelete,
  onRetry,
  onSaved,
}: {
  allowed: boolean;
  token: string;
  sources: KnowledgeSource[];
  loading: boolean;
  error: unknown;
  canCreate: boolean;
  canUpdate: boolean;
  canDelete: boolean;
  onRetry: () => void;
  onSaved: () => void;
}) {
  async function remove(source: KnowledgeSource) {
    const confirmed = window.confirm(
      `Delete “${source.name}” and all ${source.document_count} saved document versions?`,
    );
    if (!confirmed) return;
    try {
      await knowledgeApi.remove(token, source.id);
      toast.success("Knowledge source deleted");
      onSaved();
    } catch (requestError) {
      toast.error(errorMessage(requestError));
    }
  }

  async function toggle(source: KnowledgeSource) {
    try {
      await knowledgeApi.setEnabled(token, source.id, !source.enabled);
      onSaved();
    } catch (requestError) {
      toast.error(errorMessage(requestError));
    }
  }

  async function refresh(source: KnowledgeSource) {
    try {
      await knowledgeApi.refresh(token, source.id);
      toast.success("Source marked for synchronization");
      onSaved();
    } catch (requestError) {
      toast.error(errorMessage(requestError));
    }
  }

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold">Sources</h2>
          <p className="text-sm text-muted-foreground">
            Manual text, Markdown files, and explicitly registered URLs.
          </p>
        </div>
        {canCreate ? (
          <KnowledgeSourceDialog
            token={token}
            onSaved={onSaved}
            trigger={
              <Button size="sm">
                <Plus />
                Add source
              </Button>
            }
          />
        ) : null}
      </div>
      <ResourceView
        allowed={allowed}
        error={error}
        loading={loading}
        loaded={!loading && !error}
        onRetry={onRetry}
        skeleton={<ListSkeleton rows={3} rowClassName="h-32 w-full" />}
      >
        {sources.length > 0 ? (
          <div className="grid gap-3">
            {sources.map((source) => (
              <SourceCard
                key={source.id}
                source={source}
                token={token}
                canUpdate={canUpdate}
                canDelete={canDelete}
                onToggle={() => void toggle(source)}
                onRefresh={() => void refresh(source)}
                onDelete={() => void remove(source)}
                onSaved={onSaved}
              />
            ))}
          </div>
        ) : (
          <Card>
            <CardContent className="flex flex-col items-center gap-2 py-10 text-center">
              <BookOpen className="size-8 text-muted-foreground" />
              <p className="font-medium">No sources yet</p>
              <p className="text-sm text-muted-foreground">
                Register trusted support material to begin building the
                knowledge base.
              </p>
            </CardContent>
          </Card>
        )}
      </ResourceView>
    </section>
  );
}

function SourceCard({
  source,
  token,
  canUpdate,
  canDelete,
  onToggle,
  onRefresh,
  onDelete,
  onSaved,
}: {
  source: KnowledgeSource;
  token: string;
  canUpdate: boolean;
  canDelete: boolean;
  onToggle: () => void;
  onRefresh: () => void;
  onDelete: () => void;
  onSaved: () => void;
}) {
  return (
    <Card>
      <CardHeader className="gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div className="min-w-0 space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <CardTitle>{source.name}</CardTitle>
            <Badge
              variant={source.status === "ready" ? "secondary" : "outline"}
            >
              {source.status}
            </Badge>
            <Badge variant="outline">{source.source_type}</Badge>
          </div>
          <CardDescription className="break-all">
            {source.origin_uri ??
              `${source.content_type ?? "Text"} · version ${source.version}`}
            {` · ${source.document_count} document version${source.document_count === 1 ? "" : "s"}`}
          </CardDescription>
          {source.ingestion_error ? (
            <p className="text-sm text-destructive">{source.ingestion_error}</p>
          ) : null}
        </div>
        <div className="flex flex-wrap gap-2">
          {canUpdate ? (
            <>
              <KnowledgeSourceDialog
                token={token}
                source={source}
                onSaved={onSaved}
                trigger={
                  <Button size="sm" variant="outline" aria-label="Edit source">
                    <Pencil />
                  </Button>
                }
              />
              <Button
                size="sm"
                variant="outline"
                onClick={onRefresh}
                aria-label="Request re-ingestion"
              >
                <RefreshCw />
              </Button>
              <Button size="sm" variant="outline" onClick={onToggle}>
                {source.enabled ? "Disable" : "Enable"}
              </Button>
            </>
          ) : null}
          {canDelete ? (
            <Button
              size="sm"
              variant="outline"
              onClick={onDelete}
              aria-label="Delete source"
            >
              <Trash2 />
            </Button>
          ) : null}
        </div>
      </CardHeader>
      <CardContent>
        <SourceHistory source={source} token={token} />
      </CardContent>
    </Card>
  );
}

function SourceHistory({
  source,
  token,
}: {
  source: KnowledgeSource;
  token: string;
}) {
  const [expanded, setExpanded] = useState(false);
  const [documents, setDocuments] = useState<KnowledgeDocument[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function toggleHistory() {
    const next = !expanded;
    setExpanded(next);
    if (next && documents === null && !error) {
      try {
        setDocuments((await knowledgeApi.documents(token, source.id)).data);
      } catch (requestError) {
        setError(errorMessage(requestError));
      }
    }
  }

  if (source.document_count === 0) return null;
  return (
    <div>
      <Button
        size="sm"
        variant="ghost"
        className="px-0"
        onClick={() => void toggleHistory()}
        aria-expanded={expanded}
      >
        <FileClock />
        {expanded ? "Hide versions" : "View versions"}
      </Button>
      {expanded ? (
        <div className="mt-3 space-y-3">
          {error ? (
            <p className="text-sm text-destructive">{error}</p>
          ) : documents ? (
            documents.map((document) => (
              <article
                key={document.id}
                className="space-y-1 rounded-lg bg-muted/50 p-3 text-sm"
              >
                <p className="font-medium">
                  Version {document.version} · {document.checksum.slice(0, 12)}
                </p>
                <p className="text-muted-foreground">
                  {document.origin_uri ??
                    document.content_type ??
                    "Manual text"}
                  {" · "}
                  {new Date(document.created_at).toLocaleString()}
                </p>
                {document.content ? (
                  <pre className="max-h-40 overflow-auto whitespace-pre-wrap text-xs text-muted-foreground">
                    {document.content}
                  </pre>
                ) : null}
              </article>
            ))
          ) : (
            <p className="text-sm text-muted-foreground">Loading versions…</p>
          )}
        </div>
      ) : null}
    </div>
  );
}
