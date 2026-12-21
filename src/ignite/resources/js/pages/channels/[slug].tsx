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
  const { can, isAdmin } = useAuth();
  const [offset, setOffset] = useState(0);
  const [deleting, setDeleting] = useState(false);

  const ready = Boolean(token && slug);
  const channel = useApiResource(
    ready ? `channel:${token}:${slug}` : null,
    () => channelsApi.get(token, slug),
  );
  const threads = useApiResource(
    ready ? `threads:${token}:${slug}:${offset}` : null,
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
            isAdmin={isAdmin}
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
        <ChannelMeta channel={current} threads={threads.data?.data} />
        <ChannelThreadList
          error={channel.error ?? threads.error}
          loading={threads.loading}
          threads={threads.data?.data}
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
