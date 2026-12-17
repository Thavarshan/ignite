import Head from "next/head";
import { useState } from "react";
import { Plus, Search } from "lucide-react";
import { PageLoader } from "@/components/auth/page-loader";
import { ChannelDialog } from "@/components/forum/channel-dialog";
import { ChannelList } from "@/components/forum/channel-list";
import { AppShell } from "@/components/layout/app-shell";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useAuth } from "@/contexts/auth-context";
import { useApiResource } from "@/hooks/use-api-resource";
import { useRequireAuth } from "@/hooks/use-require-auth";
import { channelsApi } from "@/lib/api";
import { firstName, greeting } from "@/lib/format";

/**
 * Signed-in home page that greets the user and lists channels, filtered by a
 * search box.
 */
export default function DashboardPage() {
  const { status, token, user } = useRequireAuth();
  const { isAdmin } = useAuth();
  const [query, setQuery] = useState("");
  const channels = useApiResource(token ? `channels:${token}` : null, () =>
    channelsApi.list(token ?? "", { limit: 100 }),
  );

  if (status !== "authenticated" || !token) {
    return <PageLoader label="Loading channels..." />;
  }

  const needle = query.trim().toLowerCase();
  const visible = (channels.data?.data ?? []).filter(
    (channel) =>
      needle === "" ||
      channel.name.toLowerCase().includes(needle) ||
      (channel.description ?? "").toLowerCase().includes(needle),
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
        <div className="relative max-w-md">
          <Search className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
          <Input
            aria-label="Search channels"
            placeholder="Search channels"
            className="pl-9"
            value={query}
            onChange={(event) => {
              setQuery(event.target.value);
            }}
          />
        </div>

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
