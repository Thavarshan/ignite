import Head from "@/lib/head";
import { useRouter } from "@/lib/router";
import { useState } from "react";
import { Pencil } from "lucide-react";
import { toast } from "sonner";
import { PageLoader } from "@/components/auth/page-loader";
import { LoadError } from "@/components/common/load-error";
import { ThreadDialog } from "@/components/forum/thread-dialog";
import { ThreadPost } from "@/components/forum/thread-post";
import { ThreadReplies } from "@/components/forum/thread-replies";
import { AppShell } from "@/components/layout/app-shell";
import { AccessDenied } from "@/components/common/access-denied";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useAuth } from "@/contexts/auth-context";
import { useApiResource, type ApiResource } from "@/hooks/use-api-resource";
import { useRequireAuth } from "@/hooks/use-require-auth";
import { repliesApi, threadsApi, type Reply, type Thread } from "@/lib/api";
import { errorMessage } from "@/lib/errors";
import { formatRelative } from "@/lib/format";

/**
 * Thread page showing the original post and its replies. Signed-in users can
 * reply, and the author can edit or delete the thread.
 */
export default function ThreadPage() {
  const router = useRouter();
  const { status, token, user } = useRequireAuth();
  const slug = typeof router.query.slug === "string" ? router.query.slug : "";

  if (status !== "authenticated" || !token) {
    return <PageLoader label="Loading thread..." />;
  }

  return <ThreadContent token={token} slug={slug} userId={user?.id} />;
}

function threadDescription(thread: Thread | undefined): string | undefined {
  return thread
    ? `Started ${formatRelative(thread.created_at)} by ${thread.author.name}`
    : undefined;
}

function canEditThread(
  thread: Thread | undefined,
  userId: number | undefined,
  canUpdate: boolean,
  isAdmin: boolean,
): thread is Thread {
  return (
    thread !== undefined &&
    (isAdmin || (canUpdate && userId === thread.author.id))
  );
}

function threadBreadcrumbs(thread: Thread | undefined, title: string) {
  return [
    { label: "Channels", href: "/dashboard" },
    ...(thread
      ? [{ label: "Channel", href: `/channels/${thread.channel_slug}` }]
      : []),
    { label: title },
  ];
}

function ThreadContent({
  token,
  slug,
  userId,
}: {
  token: string;
  slug: string;
  userId: number | undefined;
}) {
  const router = useRouter();
  const { can, isAdmin } = useAuth();
  const canReadThread = can("threads:read");
  const canReadReplies = can("replies:read");
  const [deleting, setDeleting] = useState(false);

  const ready = Boolean(token && slug);
  const thread = useApiResource(
    threadResourceKey(ready, canReadThread, token, slug),
    () => threadsApi.get(token, slug),
  );
  const replies = useApiResource(
    threadResourceKey(
      ready && canReadThread,
      canReadReplies,
      token,
      slug,
      "replies",
    ),
    () => repliesApi.listForThread(token, slug, { limit: 100 }),
  );

  const current = thread.data;
  const title = current?.title ?? "Thread";

  async function handleDeleteThread() {
    setDeleting(true);
    try {
      await threadsApi.remove(token, slug);
      toast.success("Thread deleted");
      await router.replace(
        current ? `/channels/${current.channel_slug}` : "/dashboard",
      );
    } catch (error) {
      toast.error(errorMessage(error));
      setDeleting(false);
    }
  }

  return (
    <>
      <Head>
        <title>{`${title} · Ignite`}</title>
      </Head>
      <AppShell
        title={title}
        description={threadDescription(current)}
        breadcrumbs={threadBreadcrumbs(current, title)}
        actions={
          <ThreadEditAction
            token={token}
            thread={current}
            userId={userId}
            canUpdate={can("threads:update")}
            isAdmin={isAdmin}
            onSaved={(saved) => {
              if (saved.slug === current?.slug) {
                thread.reload();
              } else {
                void router.replace(`/threads/${saved.slug}`);
              }
            }}
          />
        }
      >
        <ThreadBody
          token={token}
          slug={slug}
          thread={thread}
          replies={replies.data?.data}
          repliesError={replies.error}
          onRepliesReload={replies.reload}
          userId={userId}
          canRead={canReadThread}
          canReadReplies={canReadReplies}
          canDeleteThread={can("threads:delete")}
          isAdmin={isAdmin}
          canCreateReply={can("replies:create")}
          canUpdateReply={can("replies:update")}
          canDeleteReply={can("replies:delete")}
          deleting={deleting}
          onDeleteThread={handleDeleteThread}
        />
      </AppShell>
    </>
  );
}

function threadResourceKey(
  ready: boolean,
  allowed: boolean,
  token: string,
  slug: string,
  resource = "thread",
): string | null {
  return ready && allowed ? `${resource}:${token}:${slug}` : null;
}

function ThreadEditAction({
  token,
  thread,
  userId,
  canUpdate,
  isAdmin,
  onSaved,
}: {
  token: string;
  thread: Thread | undefined;
  userId: number | undefined;
  canUpdate: boolean;
  isAdmin: boolean;
  onSaved: (thread: Thread) => void;
}) {
  if (!thread || !canEditThread(thread, userId, canUpdate, isAdmin)) {
    return null;
  }

  return (
    <ThreadDialog
      token={token}
      channelSlug={thread.channel_slug}
      thread={thread}
      onSaved={onSaved}
      trigger={
        <Button variant="outline" size="sm">
          <Pencil />
          Edit
        </Button>
      }
    />
  );
}

interface ThreadBodyProps {
  token: string;
  slug: string;
  thread: ApiResource<Thread>;
  replies: Reply[] | undefined;
  repliesError: unknown;
  onRepliesReload: () => void;
  userId: number | undefined;
  canRead: boolean;
  canReadReplies: boolean;
  canDeleteThread: boolean;
  isAdmin: boolean;
  canCreateReply: boolean;
  canUpdateReply: boolean;
  canDeleteReply: boolean;
  deleting: boolean;
  onDeleteThread: () => Promise<void>;
}

function ThreadBody({
  token,
  slug,
  thread,
  replies,
  repliesError,
  onRepliesReload,
  userId,
  canRead,
  canReadReplies,
  canDeleteThread,
  isAdmin,
  canCreateReply,
  canUpdateReply,
  canDeleteReply,
  deleting,
  onDeleteThread,
}: ThreadBodyProps) {
  const current = thread.data;

  if (!canRead) {
    return <AccessDenied />;
  }
  if (thread.error) {
    return <LoadError error={thread.error} onRetry={thread.reload} />;
  }
  if (thread.loading && !current) {
    return <Skeleton className="h-40 w-full rounded-xl" />;
  }
  if (!current) {
    return null;
  }

  return (
    <>
      <ThreadPost
        thread={current}
        canDelete={isAdmin || (canDeleteThread && userId === current.author.id)}
        deleting={deleting}
        onDelete={onDeleteThread}
      />
      <ThreadReplies
        token={token}
        threadSlug={slug}
        authorName={current.author.name}
        authorId={current.author.id}
        replies={replies}
        error={repliesError}
        userId={userId}
        isAdmin={isAdmin}
        canRead={canReadReplies}
        canCreate={canCreateReply}
        canUpdate={canUpdateReply}
        canDelete={canDeleteReply}
        onReload={onRepliesReload}
      />
    </>
  );
}
