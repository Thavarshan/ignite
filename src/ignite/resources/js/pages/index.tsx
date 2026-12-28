import Head from "@/lib/head";
import Link from "@/lib/link";
import { useRouter } from "@/lib/router";
import { useEffect } from "react";
import { Bot, Hash, MessageSquare, ShieldCheck } from "lucide-react";
import { PageLoader } from "@/components/auth/page-loader";
import { Brand } from "@/components/common/brand";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { useAuth } from "@/contexts/auth-context";

const FEATURES = [
  {
    icon: Hash,
    title: "Channels and threads",
    text: "Organise discussions by channel and keep every reply in context.",
  },
  {
    icon: Bot,
    title: "AI workflows",
    text: "Queue model runs with idempotent requests and follow them to completion.",
  },
  {
    icon: ShieldCheck,
    title: "Roles and permissions",
    text: "Grant access per resource and action, managed from the admin console.",
  },
  {
    icon: MessageSquare,
    title: "Notifications",
    text: "Mail and in-app updates for replies, assignments and account changes.",
  },
];

/**
 * Landing page. Signed-in users are sent to the dashboard, and visitors see a
 * short list of what Ignite offers.
 */
export default function HomePage() {
  const router = useRouter();
  const { status } = useAuth();

  useEffect(() => {
    if (status === "authenticated") {
      void router.replace("/dashboard");
    }
  }, [router, status]);

  if (status !== "unauthenticated") {
    return <PageLoader label="Loading..." />;
  }

  return (
    <>
      <Head>
        <title>Ignite</title>
      </Head>
      <div className="min-h-screen bg-background">
        <header className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
          <Brand href="/" />
          <div className="flex items-center gap-2">
            <Button asChild variant="ghost" size="sm">
              <Link href="/login">Sign in</Link>
            </Button>
            <Button asChild size="sm">
              <Link href="/register">Create account</Link>
            </Button>
          </div>
        </header>

        <section className="mx-auto max-w-3xl px-4 py-16 text-center sm:px-6 sm:py-20">
          <Badge variant="secondary" className="mb-6">
            Channels, threads and AI in one workspace
          </Badge>
          <h1 className="text-4xl font-semibold tracking-tight sm:text-5xl">
            Discuss, automate and govern in one place.
          </h1>
          <p className="mx-auto mt-5 max-w-xl text-lg text-muted-foreground">
            Ignite brings channels, threads, AI workflows and role-based access
            together in a single, minimal workspace.
          </p>
          <div className="mt-8 flex justify-center gap-3">
            <Button asChild size="lg">
              <Link href="/register">Get started</Link>
            </Button>
            <Button asChild size="lg" variant="outline">
              <Link href="/login">Sign in</Link>
            </Button>
          </div>
        </section>

        <section className="mx-auto grid max-w-6xl gap-4 px-4 pb-16 sm:grid-cols-2 sm:px-6 sm:pb-24">
          {FEATURES.map((feature) => (
            <Card
              key={feature.title}
              className="transition-all hover:-translate-y-0.5 hover:border-primary/40 hover:shadow-md"
            >
              <CardHeader>
                <span className="mb-2 flex size-9 items-center justify-center rounded-lg bg-accent text-accent-foreground">
                  <feature.icon className="size-4" />
                </span>
                <CardTitle className="text-base">{feature.title}</CardTitle>
                <CardDescription>{feature.text}</CardDescription>
              </CardHeader>
            </Card>
          ))}
        </section>
      </div>
    </>
  );
}
