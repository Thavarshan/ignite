import Head from "@/lib/head";
import { useState } from "react";
import { Plus, Search } from "lucide-react";
import { PageLoader } from "@/components/auth/page-loader";
import { ChannelDialog } from "@/components/forum/channel-dialog";
import { ChannelStats } from "@/components/forum/channel-stats";
import { ChannelList } from "@/components/forum/channel-list";
import { AppShell } from "@/components/layout/app-shell";
import { AccessDenied } from "@/components/common/access-denied";
import { Button } from "@/components/ui/button";
import {
  InputGroup,
  InputGroupAddon,
  InputGroupInput,
} from "@/components/ui/input-group";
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
  const [query, setQuery] = useState("");
  const [loadedAt] = useState(() => Date.now());
  const channels = useApiResource(
    canReadChannels ? `channels:${token}` : null,
    () => channelsApi.list(token, { limit: 100 }),
  );

  const needle = normalizeQuery(query);
  const visible = (channels.data?.data ?? []).filter((channel) =>
    matchesQuery(needle, channel.name, channel.description),
  );

  return (
    <>
      <Head>
        <title>Channels · Ignite</title>
      </Head>
      <AppShell
        title={user ? `${greeting()}, ${firstName(user.name)}` : "Channels"}
        description="Find the right channel, or start a conversation in one."
        actions={
          can("channels:create") ? (
            <ChannelDialog
              token={token}
              onSaved={() => {
                channels.reload();
              }}
              trigger={
                <Button size="sm">
                  <Plus />
                  New channel
                </Button>
              }
            />
          ) : null
        }
      >
        <DashboardChannelList
          canRead={canReadChannels}
          canCreate={can("channels:create")}
          channels={visible}
          allChannels={channels.data?.data ?? []}
          error={channels.error}
          loading={channels.loading}
          loaded={Boolean(channels.data)}
          statsLoading={channels.loading && !channels.data}
          now={loadedAt}
          searching={needle !== ""}
          query={query}
          onQueryChange={setQuery}
          onRetry={channels.reload}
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
      <InputGroup className="max-w-md bg-card">
        <InputGroupAddon>
          <Search />
        </InputGroupAddon>
        <InputGroupInput
          aria-label="Search channels"
          placeholder="Search channels"
          value={query}
          onChange={(event) => {
            onQueryChange(event.target.value);
          }}
        />
      </InputGroup>
      <ChannelList
        channels={channels}
        error={error}
        loading={loading}
        loaded={loaded}
        searching={searching}
        canCreateChannel={canCreate}
        onRetry={onRetry}
      />
    </>
  );
}
