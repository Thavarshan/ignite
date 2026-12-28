import Head from "@/lib/head";
import { useRouter } from "@/lib/router";
import { useState } from "react";
import { toast } from "sonner";
import { PageLoader } from "@/components/auth/page-loader";
import { ChannelActions } from "@/components/forum/channel-actions";
import { ChannelMeta } from "@/components/forum/channel-meta";
import { ChannelNotFound } from "@/components/forum/channel-not-found";
import { ChannelThreadList } from "@/components/forum/channel-thread-list";
import { PAGE_SIZE } from "@/components/common/page-size";
import { AppShell } from "@/components/layout/app-shell";
import { AccessDenied } from "@/components/common/access-denied";
import { useAuth } from "@/contexts/auth-context";
import { useApiResource } from "@/hooks/use-api-resource";
import { useRequireAuth } from "@/hooks/use-require-auth";
import {
  ApiError,
  channelsApi,
  threadsApi,
  type Channel,
  type Thread,
} from "@/lib/api";
import { errorMessage } from "@/lib/errors";

/**
 * Page for one channel. Lists its threads with paging and lets the user start a
 * new thread.
 */
export default function ChannelPage() {
  const router = useRouter();
  const { status, token } = useRequireAuth();
  const slug = typeof router.query.slug === "string" ? router.query.slug : "";

  if (status !== "authenticated" || !token) {
    return <PageLoader label="Loading channel..." />;
  }

  return <ChannelContent token={token} slug={slug} />;
}

function isNotFound(error: unknown): boolean {
  return error instanceof ApiError && error.status === 404;
}

function channelDescription(channel: Channel | undefined): string | undefined {
  return channel?.description ?? undefined;
}

function ChannelContent({ token, slug }: { token: string; slug: string }) {
  const router = useRouter();
  const { can } = useAuth();
  const canReadChannel = can("channels:read");
  const canReadThreads = can("threads:read");
  const [offset, setOffset] = useState(0);
  const [deleting, setDeleting] = useState(false);

  const ready = Boolean(token && slug);
  const channel = useApiResource(
    channelResourceKey(ready, canReadChannel, token, slug),
    () => channelsApi.get(token, slug),
  );
  const threads = useApiResource(
    channelResourceKey(
      ready,
      canReadThreads,
      token,
      slug,
      "threads",
      String(offset),
    ),
    () =>
      threadsApi.listForChannel(token, slug, {
        limit: PAGE_SIZE,
        offset,
      }),
  );

  if (isNotFound(channel.error)) {
    return <ChannelNotFound />;
  }

  const current = channel.data;
  const name = current?.name ?? "Channel";

  async function handleDelete() {
    setDeleting(true);
    try {
      await channelsApi.remove(token, slug);
      toast.success("Channel deleted");
      await router.replace("/dashboard");
    } catch (error) {
      toast.error(errorMessage(error));
      setDeleting(false);
    }
  }

  function handleThreadSaved(thread: Thread) {
    setOffset(0);
    threads.reload();
    void router.push(`/threads/${thread.slug}`);
  }

  return (
    <>
      <Head>
        <title>{`${name} · Ignite`}</title>
      </Head>
      <AppShell
        title={name}
        description={channelDescription(current)}
        breadcrumbs={[
          { label: "Channels", href: "/dashboard" },
          { label: name },
        ]}
        actions={
          <ChannelActions
            token={token}
            slug={slug}
            channel={current}
            canEdit={can("channels:update")}
            canDelete={can("channels:delete")}
            canStartThread={can("threads:create")}
            deleting={deleting}
            onChannelSaved={(saved) => {
              if (saved.slug === slug) {
                channel.reload();
              } else {
                void router.replace(`/channels/${saved.slug}`);
              }
            }}
            onDelete={handleDelete}
            onThreadSaved={handleThreadSaved}
          />
        }
      >
        <ChannelPageContent
          canReadChannel={canReadChannel}
          canReadThreads={canReadThreads}
          channel={current}
          threads={threads.data?.data}
          channelError={channel.error}
          threadsError={threads.error}
          threadsLoading={threads.loading}
          offset={offset}
          onOffsetChange={setOffset}
          onRetry={() => {
            channel.reload();
            threads.reload();
          }}
        />
      </AppShell>
    </>
  );
}

function channelResourceKey(
  ready: boolean,
  allowed: boolean,
  token: string,
  slug: string,
  resource = "channel",
  suffix?: string,
): string | null {
  return ready && allowed
    ? `${resource}:${token}:${slug}${suffix ? `:${suffix}` : ""}`
    : null;
}

function ChannelPageContent({
  canReadChannel,
  canReadThreads,
  channel,
  threads,
  channelError,
  threadsError,
  threadsLoading,
  offset,
  onOffsetChange,
  onRetry,
}: {
  canReadChannel: boolean;
  canReadThreads: boolean;
  channel: Channel | undefined;
  threads: Thread[] | undefined;
  channelError: unknown;
  threadsError: unknown;
  threadsLoading: boolean;
  offset: number;
  onOffsetChange: (offset: number) => void;
  onRetry: () => void;
}) {
  if (!canReadChannel) {
    return <AccessDenied />;
  }

  return (
    <>
      <ChannelMeta channel={channel} threads={threads} />
      {canReadThreads ? (
        <ChannelThreadList
          error={channelError ?? threadsError}
          loading={threadsLoading}
          threads={threads}
          offset={offset}
          onOffsetChange={onOffsetChange}
          onRetry={onRetry}
        />
      ) : (
        <AccessDenied />
      )}
    </>
  );
}
