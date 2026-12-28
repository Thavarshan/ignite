import { useState, type ReactNode, type SubmitEvent } from "react";
import {
  AlertCircle,
  BookOpen,
  CheckCircle2,
  Database,
  FileClock,
  FileText,
  Link2,
  Pencil,
  Plus,
  RefreshCw,
  Trash2,
} from "lucide-react";
import { toast } from "sonner";
import { Hint } from "@/components/common/hint";
import { KnowledgeSourceDialog } from "@/components/admin/knowledge-source-dialog";
import { PageLoader } from "@/components/auth/page-loader";
import { ListSkeleton } from "@/components/common/list-skeleton";
import { ResourceView } from "@/components/common/resource-view";
import { AppShell } from "@/components/layout/app-shell";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { useAuth } from "@/contexts/auth-context";
import { useApiResource } from "@/hooks/use-api-resource";
import { useRequireAuth } from "@/hooks/use-require-auth";
import { useSaveAction } from "@/hooks/use-save-action";
import {
  knowledgeApi,
  type KnowledgeBase,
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
  const allowed = can("knowledge_bases:read") && can("knowledge_sources:read");
  const base = useApiResource(
    authorizedResourceKey(allowed, "knowledge-base", token),
    () => knowledgeApi.base(token),
  );
  const sources = useApiResource(
    authorizedResourceKey(allowed, "knowledge-sources", token),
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
          <KnowledgeBaseOverview
            base={base.data}
            sources={sources.data?.data ?? []}
            canUpdate={can("knowledge_bases:update")}
            token={token}
            onSaved={base.reload}
          />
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

function authorizedResourceKey(
  allowed: boolean,
  resource: "knowledge-base" | "knowledge-sources",
  token: string,
): string | null {
  return allowed ? `${resource}:${token}` : null;
}

function KnowledgeBaseOverview({
  base,
  sources,
  canUpdate,
  token,
  onSaved,
}: {
  base: KnowledgeBase | null | undefined;
  sources: KnowledgeSource[];
  canUpdate: boolean;
  token: string;
  onSaved: () => void;
}) {
  if (!base) return null;
  return (
    <>
      <KnowledgeSummary sources={sources} />
      <KnowledgeBaseSettings
        base={base}
        canUpdate={canUpdate}
        token={token}
        onSaved={onSaved}
      />
    </>
  );
}

function KnowledgeSummary({ sources }: { sources: KnowledgeSource[] }) {
  const enabled = sources.filter((source) => source.enabled).length;
  const failed = sources.filter((source) => source.status === "failed").length;

  return (
    <div className="grid gap-4 sm:grid-cols-3">
      <SummaryCard
        icon={<BookOpen />}
        label="Registered sources"
        value={sources.length}
      />
      <SummaryCard
        icon={<CheckCircle2 />}
        label="Enabled sources"
        value={enabled}
      />
      <SummaryCard
        icon={<AlertCircle />}
        label="Sources needing attention"
        value={failed}
      />
    </div>
  );
}

function SummaryCard({
  icon,
  label,
  value,
}: {
  icon: ReactNode;
  label: string;
  value: number;
}) {
  return (
    <Card size="sm">
      <CardContent className="flex items-center gap-3">
        <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-accent text-accent-foreground [&_svg]:size-4">
          {icon}
        </span>
        <div className="min-w-0">
          <p className="text-xl font-semibold tracking-tight">{value}</p>
          <p className="text-xs text-muted-foreground">{label}</p>
        </div>
      </CardContent>
    </Card>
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
      <CardHeader className="flex-row items-start gap-3">
        <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-accent text-accent-foreground [&_svg]:size-4">
          <Database />
        </span>
        <div className="min-w-0 space-y-1">
          <CardTitle>Application knowledge</CardTitle>
          <CardDescription>
            A shared collection of approved support content. Access is managed
            through knowledge-base and source permissions.
          </CardDescription>
        </div>
      </CardHeader>
      <CardContent>
        <form
          className="grid gap-4 sm:grid-cols-2"
          onSubmit={(event) => void update(event)}
        >
          <div className="space-y-2">
            <Label htmlFor="knowledge-base-name">Name</Label>
            <Input
              id="knowledge-base-name"
              required
              maxLength={160}
              disabled={!canUpdate}
              value={name ?? base.name}
              onChange={(event) => {
                setName(event.target.value);
              }}
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="knowledge-base-description">Description</Label>
            <Textarea
              id="knowledge-base-description"
              rows={2}
              maxLength={4000}
              disabled={!canUpdate}
              value={description ?? base.description ?? ""}
              onChange={(event) => {
                setDescription(event.target.value);
              }}
            />
            {canUpdate ? (
              <p className="text-xs text-muted-foreground">
                Keep this concise; it helps administrators identify the content
                collection.
              </p>
            ) : null}
          </div>
          {canUpdate ? (
            <div className="flex justify-end border-t pt-4 sm:col-span-2">
              <Button type="submit" disabled={pending}>
                {pending ? "Saving…" : "Save changes"}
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
        <div className="flex min-w-0 items-center gap-3">
          <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-accent text-accent-foreground [&_svg]:size-4">
            <FileText />
          </span>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="text-lg font-semibold tracking-tight">Sources</h2>
              <Badge variant="outline">{sources.length}</Badge>
            </div>
            <p className="text-sm text-muted-foreground">
              Approved text, Markdown files, and registered URLs.
            </p>
          </div>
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
          <Empty className="min-h-56 border bg-card">
            <EmptyHeader>
              <EmptyMedia variant="icon">
                <BookOpen />
              </EmptyMedia>
              <EmptyTitle>No sources yet</EmptyTitle>
              <EmptyDescription>
                Add approved support material to start building the knowledge
                base.
              </EmptyDescription>
            </EmptyHeader>
          </Empty>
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
  const [deleteOpen, setDeleteOpen] = useState(false);
  return (
    <Card>
      <CardHeader className="gap-3 sm:flex-row sm:items-start sm:justify-between">
        <SourceCardDetails source={source} />
        <div
          className="flex flex-wrap items-center gap-1"
          role="group"
          aria-label={`Actions for ${source.name}`}
        >
          {canUpdate ? (
            <>
              <KnowledgeSourceDialog
                token={token}
                source={source}
                onSaved={onSaved}
                trigger={
                  <Hint label="Edit source">
                    <Button
                      size="icon-sm"
                      variant="ghost"
                      aria-label="Edit source"
                    >
                      <Pencil />
                    </Button>
                  </Hint>
                }
              />
              <Hint label="Request re-ingestion">
                <Button
                  size="icon-sm"
                  variant="ghost"
                  onClick={onRefresh}
                  aria-label="Request re-ingestion"
                >
                  <RefreshCw />
                </Button>
              </Hint>
              <Button size="sm" variant="outline" onClick={onToggle}>
                {source.enabled ? "Disable" : "Enable"}
              </Button>
            </>
          ) : null}
          {canDelete ? (
            <AlertDialog open={deleteOpen} onOpenChange={setDeleteOpen}>
              <Hint label="Delete source">
                <AlertDialogTrigger asChild>
                  <Button
                    size="icon-sm"
                    variant="ghost"
                    className="text-destructive hover:text-destructive"
                    aria-label="Delete source"
                  >
                    <Trash2 />
                  </Button>
                </AlertDialogTrigger>
              </Hint>
              <AlertDialogContent>
                <AlertDialogHeader>
                  <AlertDialogTitle>Delete {source.name}?</AlertDialogTitle>
                  <AlertDialogDescription>
                    This permanently removes the source and its{" "}
                    {source.document_count} saved document version
                    {source.document_count === 1 ? "" : "s"}.
                  </AlertDialogDescription>
                </AlertDialogHeader>
                <AlertDialogFooter>
                  <AlertDialogCancel>Cancel</AlertDialogCancel>
                  <AlertDialogAction variant="destructive" onClick={onDelete}>
                    Delete source
                  </AlertDialogAction>
                </AlertDialogFooter>
              </AlertDialogContent>
            </AlertDialog>
          ) : null}
        </div>
      </CardHeader>
      <CardContent>
        <SourceHistory source={source} token={token} />
      </CardContent>
    </Card>
  );
}

function SourceCardDetails({ source }: { source: KnowledgeSource }) {
  return (
    <div className="min-w-0 space-y-1">
      <div className="flex items-start gap-3">
        <span className="mt-0.5 flex size-9 shrink-0 items-center justify-center rounded-lg bg-muted text-muted-foreground [&_svg]:size-4">
          {source.source_type === "url" ? <Link2 /> : <FileText />}
        </span>
        <div className="min-w-0 space-y-1">
          <div className="flex flex-wrap items-center gap-2">
            <CardTitle>{source.name}</CardTitle>
            <Badge
              variant={source.status === "failed" ? "destructive" : "outline"}
              className={`capitalize ${SOURCE_STATUS_CLASSES.get(source.status) ?? ""}`}
            >
              {source.status}
            </Badge>
            <Badge variant="secondary">
              {sourceTypeLabel(source.source_type)}
            </Badge>
            <Badge variant={source.enabled ? "outline" : "secondary"}>
              {source.enabled ? "Enabled" : "Disabled"}
            </Badge>
          </div>
          <CardDescription className="break-all">
            {source.origin_uri ??
              `${source.content_type ?? "Text"} · version ${source.version}`}
            {` · ${source.document_count} document version${source.document_count === 1 ? "" : "s"}`}
          </CardDescription>
        </div>
      </div>
      {source.ingestion_error ? (
        <p className="rounded-lg bg-destructive/5 px-3 py-2 text-sm text-destructive sm:ml-12">
          {source.ingestion_error}
        </p>
      ) : null}
    </div>
  );
}

const SOURCE_STATUS_CLASSES = new Map<KnowledgeSource["status"], string>([
  ["pending", "border-warning/30 bg-warning/10 text-warning"],
  ["ready", "border-success/30 bg-success/10 text-success"],
]);

function sourceTypeLabel(sourceType: KnowledgeSource["source_type"]): string {
  switch (sourceType) {
    case "manual":
      return "Manual text";
    case "upload":
      return "File upload";
    case "url":
      return "Registered URL";
  }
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
    <div className="border-t pt-3">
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
        <div className="mt-3 space-y-3 border-l pl-4">
          {error ? (
            <p className="text-sm text-destructive">{error}</p>
          ) : documents ? (
            documents.map((document) => (
              <article
                key={document.id}
                className="space-y-1.5 rounded-lg border bg-card p-3 text-sm"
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
