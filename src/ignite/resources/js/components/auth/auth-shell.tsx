import type { ReactNode } from "react";
import Link from "@/lib/link";
import { Bot, Flame, Hash, ShieldCheck } from "lucide-react";

interface AuthShellProps {
  title: string;
  description: string;
  children: ReactNode;
  footer?: ReactNode;
}

/**
 * Responsive two-column authentication layout inspired by shadcn login-02.
 * The form sits beside Ignite's feature highlights on large screens.
 */
export function AuthShell({
  title,
  description,
  children,
  footer,
}: AuthShellProps) {
  return (
    <main className="grid min-h-svh lg:grid-cols-2">
      <div className="flex flex-col gap-4 bg-gradient-to-br from-background via-background to-primary/5 p-6 md:p-10">
        <div className="flex justify-center gap-2 md:justify-start">
          <Link href="/" className="flex items-center gap-2 font-medium">
            <span className="flex size-6 items-center justify-center rounded-md bg-primary text-primary-foreground">
              <Flame className="size-4" />
            </span>
            Ignite
          </Link>
        </div>
        <div className="flex flex-1 items-center justify-center py-8">
          <section className="w-full max-w-xs space-y-6">
            <header className="flex flex-col items-center gap-1 text-center">
              <h1 className="text-2xl font-bold">{title}</h1>
              <p className="text-balance text-sm text-muted-foreground">
                {description}
              </p>
            </header>
            {children}
            {footer ? (
              <p className="text-center text-sm text-muted-foreground">
                {footer}
              </p>
            ) : null}
          </section>
        </div>
      </div>

      <aside
        aria-label="What Ignite offers"
        className="hidden flex-col justify-center gap-12 border-l bg-gradient-to-br from-muted/50 via-accent/20 to-primary/10 p-12 lg:flex"
      >
        <div className="space-y-8">
          <h2 className="max-w-md text-3xl font-semibold tracking-tight">
            Discuss, automate and govern in one place.
          </h2>
          <ul className="space-y-5">
            <li className="flex gap-4">
              <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-accent text-accent-foreground">
                <Hash className="size-4" />
              </span>
              <div className="leading-snug">
                <p className="text-sm font-medium">
                  Conversations that stay organised
                </p>
                <p className="text-sm text-muted-foreground">
                  Channels and threads keep every reply in context.
                </p>
              </div>
            </li>
            <li className="flex gap-4">
              <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-accent text-accent-foreground">
                <Bot className="size-4" />
              </span>
              <div className="leading-snug">
                <p className="text-sm font-medium">
                  AI that works alongside people
                </p>
                <p className="text-sm text-muted-foreground">
                  Queue model runs and follow them to completion.
                </p>
              </div>
            </li>
            <li className="flex gap-4">
              <span className="flex size-9 shrink-0 items-center justify-center rounded-lg bg-accent text-accent-foreground">
                <ShieldCheck className="size-4" />
              </span>
              <div className="leading-snug">
                <p className="text-sm font-medium">Access you control</p>
                <p className="text-sm text-muted-foreground">
                  Roles and permissions for every resource and action.
                </p>
              </div>
            </li>
          </ul>
        </div>
        <p className="text-xs text-muted-foreground">
          Your account works across every channel and workflow.
        </p>
      </aside>
    </main>
  );
}
