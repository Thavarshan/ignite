import { Activity, Clock, Hash } from "lucide-react";
import { StatCard } from "@/components/common/stat-card";
import type { Channel } from "@/lib/api";
import { formatRelative } from "@/lib/format";

const DAY_MS = 24 * 60 * 60 * 1000;

interface ChannelStatsProps {
  channels: Channel[];
  loading: boolean;
  now: number;
}

function newestOf(channels: Channel[]): Channel | undefined {
  return channels.reduce<Channel | undefined>(
    (latest, channel) =>
      latest === undefined ||
      Date.parse(channel.updated_at) > Date.parse(latest.updated_at)
        ? channel
        : latest,
    undefined,
  );
}

/**
 * Three cards summarising the channels: how many there are, how many saw
 * activity in the last day, and which one was active most recently. now is the
 * time, in milliseconds, that "the last day" is counted back from.
 */
export function ChannelStats({ channels, loading, now }: ChannelStatsProps) {
  const active = channels.filter(
    (channel) => Date.parse(channel.updated_at) > now - DAY_MS,
  ).length;
  const newest = newestOf(channels);

  return (
    <div className="grid gap-4 sm:grid-cols-3">
      <StatCard
        icon={<Hash />}
        label="Channels"
        value={channels.length}
        loading={loading}
      />
      <StatCard
        icon={<Activity />}
        label="Active in the last day"
        value={active}
        loading={loading}
      />
      <StatCard
        icon={<Clock />}
        label="Latest activity"
        value={newest ? formatRelative(newest.updated_at) : "None yet"}
        detail={newest ? `In ${newest.name}` : undefined}
        loading={loading}
      />
    </div>
  );
}
