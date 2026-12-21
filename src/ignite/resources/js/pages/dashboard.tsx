import Head from "@/lib/head";
import { useState } from "react";
import { Plus, Search } from "lucide-react";
import { PageLoader } from "@/components/auth/page-loader";
import { ChannelDialog } from "@/components/forum/channel-dialog";
import { ChannelStats } from "@/components/forum/channel-stats";
import { ChannelList } from "@/components/forum/channel-list";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import {
  InputGroup,
  InputGroupAddon,
  InputGroupInput,
} from "@/components/ui/input-group";
import { useAuth } from "@/contexts/auth-context";
import { useApiResource } from "@/hooks/use-api-resource";
import { useRequireAuth } from "@/hooks/use-require-auth";
import { channelsApi, type User } from "@/lib/api";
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
  const { isAdmin } = useAuth();
  const [query, setQuery] = useState("");
  const [loadedAt] = useState(() => Date.now());
  const channels = useApiResource(`channels:${token}`, () =>
    channelsApi.list(token, { limit: 100 }),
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
          isAdmin ? (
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
        {channels.error ? null : (
          <ChannelStats
            channels={channels.data?.data ?? []}
            loading={channels.loading && !channels.data}
            now={loadedAt}
          />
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
              setQuery(event.target.value);
            }}
          />
        </InputGroup>

        <ChannelList
          channels={visible}
          error={channels.error}
          loading={channels.loading}
          loaded={Boolean(channels.data)}
          searching={needle !== ""}
          isAdmin={isAdmin}
          onRetry={channels.reload}
        />
      </AppShell>
    </>
  );
}
