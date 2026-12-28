import Head from "@/lib/head";
import { useState, type ReactNode } from "react";
import { Plus } from "lucide-react";
import { PageLoader } from "@/components/auth/page-loader";
import { ChannelDialog } from "@/components/forum/channel-dialog";
import { ChannelStats } from "@/components/forum/channel-stats";
import { ChannelList } from "@/components/forum/channel-list";
import { SearchField } from "@/components/common/search-field";
import { AppShell } from "@/components/layout/app-shell";
import { AccessDenied } from "@/components/common/access-denied";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/contexts/auth-context";
import { useApiResource } from "@/hooks/use-api-resource";
import { useRequireAuth } from "@/hooks/use-require-auth";
import { channelsApi, type Channel, type User } from "@/lib/api";
import { firstName, greeting } from "@/lib/format";
import { matchesQuery, normalizeQuery } from "@/lib/search";

/**
 * Signed-in home page that greets the user and lists channels, filtered by a
 * search box.
 */
export default function DashboardPage() {
  const { status, token, user } = useRequireAuth();

  if (status !== "authenticated" || !token) {
    return <PageLoader label="Loading channels..." />;
  }

  return <DashboardContent token={token} user={user} />;
}

function DashboardContent({
  token,
  user,
}: {
  token: string;
  user: User | null;
}) {
  const { can } = useAuth();
  const canReadChannels = can("channels:read");
  const canCreateChannels = can("channels:create");
  const dashboard = useDashboardChannels(token, canReadChannels);

  return (
    <DashboardPageContent
      token={token}
      user={user}
      canReadChannels={canReadChannels}
      canCreateChannels={canCreateChannels}
      dashboard={dashboard}
    />
  );
}

function useDashboardChannels(token: string, canReadChannels: boolean) {
  const [query, setQuery] = useState("");
  const [loadedAt] = useState(() => Date.now());
  const resource = useApiResource(
    canReadChannels ? `channels:${token}` : null,
    () => channelsApi.list(token, { limit: 100 }),
  );
  const needle = normalizeQuery(query);
  const allChannels = resource.data?.data ?? [];
  const visibleChannels = allChannels.filter((channel) =>
    matchesQuery(needle, channel.name, channel.description),
  );

  return {
    resource,
    query,
    setQuery,
    loadedAt,
    allChannels,
    visibleChannels,
    searching: needle !== "",
  };
}

function DashboardPageContent({
  token,
  user,
  canReadChannels,
  canCreateChannels,
  dashboard,
}: {
  token: string;
  user: User | null;
  canReadChannels: boolean;
  canCreateChannels: boolean;
  dashboard: ReturnType<typeof useDashboardChannels>;
}) {
  const {
    resource,
    query,
    setQuery,
    loadedAt,
    allChannels,
    visibleChannels,
    searching,
  } = dashboard;
  const showEmptyCreate =
    canCreateChannels &&
    resource.data !== undefined &&
    allChannels.length === 0;
  const createAction = canCreateChannels ? (
    <ChannelDialog
      token={token}
      onSaved={() => {
        resource.reload();
      }}
      trigger={
        <Button size="sm">
          <Plus />
          {showEmptyCreate ? "Create channel" : "New channel"}
        </Button>
      }
    />
  ) : null;

  return (
    <>
      <Head>
        <title>Channels · Ignite</title>
      </Head>
      <AppShell
        title={user ? `${greeting()}, ${firstName(user.name)}` : "Channels"}
        description="Find the right channel, or start a conversation in one."
        actions={showEmptyCreate ? null : createAction}
      >
        <DashboardChannelList
          canRead={canReadChannels}
          canCreate={canCreateChannels}
          channels={visibleChannels}
          allChannels={allChannels}
          error={resource.error}
          loading={resource.loading}
          loaded={Boolean(resource.data)}
          statsLoading={resource.loading && !resource.data}
          now={loadedAt}
          searching={searching}
          query={query}
          totalChannels={allChannels.length}
          createAction={showEmptyCreate ? createAction : null}
          onQueryChange={setQuery}
          onRetry={resource.reload}
        />
      </AppShell>
    </>
  );
}

function DashboardChannelList({
  canRead,
  canCreate,
  channels,
  allChannels,
  error,
  loading,
  loaded,
  statsLoading,
  now,
  searching,
  query,
  totalChannels,
  createAction,
  onQueryChange,
  onRetry,
}: {
  canRead: boolean;
  canCreate: boolean;
  channels: Channel[];
  allChannels: Channel[];
  error: unknown;
  loading: boolean;
  loaded: boolean;
  statsLoading: boolean;
  now: number;
  searching: boolean;
  query: string;
  totalChannels: number;
  createAction: ReactNode;
  onQueryChange: (query: string) => void;
  onRetry: () => void;
}) {
  if (!canRead) {
    return <AccessDenied />;
  }

  return (
    <>
      {error ? null : (
        <ChannelStats channels={allChannels} loading={statsLoading} now={now} />
      )}
      <div className="flex flex-wrap items-center gap-x-3 gap-y-2">
        <SearchField
          label="Search channels"
          placeholder="Search channels"
          value={query}
          onChange={onQueryChange}
          clearLabel="Clear search field"
          className="max-w-md"
        />
        {searching && !error && loaded ? (
          <p
            className="text-sm whitespace-nowrap text-muted-foreground"
            aria-live="polite"
            aria-atomic="true"
          >
            {channels.length} of {totalChannels}{" "}
            {totalChannels === 1 ? "channel" : "channels"}
          </p>
        ) : null}
      </div>
      <ChannelList
        channels={channels}
        error={error}
        loading={loading}
        loaded={loaded}
        searching={searching}
        query={query}
        onClearSearch={() => {
          onQueryChange("");
        }}
        canCreateChannel={canCreate}
        createAction={createAction}
        onRetry={onRetry}
      />
    </>
  );
}
