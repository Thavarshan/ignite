import type { ReactNode } from "react";
import Link from "@/lib/link";
import { Bot, Flame, Hash, ShieldCheck } from "lucide-react";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";

interface AuthShellProps {
  title: string;
  description: string;
  children: ReactNode;
  footer?: ReactNode;
}

const HIGHLIGHTS = [
  {
    icon: Hash,
    title: "Conversations that stay organised",
    text: "Channels and threads keep every reply in context.",
  },
  {
    icon: Bot,
    title: "AI that works alongside people",
    text: "Queue model runs and follow them to completion.",
  },
  {
    icon: ShieldCheck,
    title: "Access you control",
    text: "Roles and permissions for every resource and action.",
  },
];

/**
 * Layout for the sign-in, registration and set-password pages. On large
 * screens a panel beside the form says what Ignite offers. Shows the title and
 * description, with an optional footer line below the card.
 */
export function AuthShell({
  title,
  description,
  children,
  footer,
}: AuthShellProps) {
  return (
    <main className="grid min-h-screen lg:grid-cols-2">
      <aside className="relative hidden flex-col justify-between overflow-hidden border-r bg-muted/40 p-12 lg:flex">
        <div
          aria-hidden
          className="pointer-events-none absolute -top-32 -left-32 size-96 rounded-full bg-primary/10 blur-3xl"
        />
        <Link
          href="/"
          aria-hidden
          tabIndex={-1}
          className="relative flex items-center gap-2 font-semibold tracking-tight"
        >
          <span className="flex size-8 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-sm">
            <Flame className="size-4" />
          </span>
          Ignite
        </Link>
        <div className="relative space-y-8">
          <p className="max-w-md text-3xl font-semibold tracking-tight">
            Discuss, automate and govern in one place.
          </p>
          <ul className="space-y-5">
            {HIGHLIGHTS.map((item) => (
              <li key={item.title} className="flex gap-4">
                <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-accent text-accent-foreground">
                  <item.icon className="size-4" />
                </span>
                <div className="leading-snug">
                  <p className="text-sm font-medium">{item.title}</p>
                  <p className="text-sm text-muted-foreground">{item.text}</p>
                </div>
              </li>
            ))}
          </ul>
        </div>
        <p className="relative text-xs text-muted-foreground">
          Your account works across every channel and workflow.
        </p>
      </aside>

      <div className="flex items-center justify-center px-4 py-12">
        <div className="w-full max-w-md space-y-6">
          <div className="flex flex-col items-center gap-2 text-center">
            <Link
              href="/"
              className="flex items-center gap-2 font-semibold tracking-tight lg:hidden"
            >
              <span className="flex size-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
                <Flame className="size-4" />
              </span>
              Ignite
            </Link>
            <h1 className="text-2xl font-semibold tracking-tight">{title}</h1>
            <p className="text-sm text-muted-foreground">{description}</p>
          </div>
          <Card className="shadow-sm">
            <CardHeader className="sr-only">
              <CardTitle>{title}</CardTitle>
              <CardDescription>{description}</CardDescription>
            </CardHeader>
            <CardContent>{children}</CardContent>
          </Card>
          {footer ? (
            <p className="text-center text-sm text-muted-foreground">
              {footer}
            </p>
          ) : null}
        </div>
      </div>
    </main>
  );
}
