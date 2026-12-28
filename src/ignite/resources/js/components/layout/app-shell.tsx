import { Fragment, useCallback, useState, type ReactNode } from "react";
import Link from "@/lib/link";
import { useRouter } from "@/lib/router";
import { ArrowUpRight, Keyboard, LogOut, Menu, UserRound } from "lucide-react";
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
} from "@/components/ui/breadcrumb";
import { CommandMenu } from "@/components/layout/command-menu";
import { ShortcutsDialog } from "@/components/layout/shortcuts-dialog";
import { Brand } from "@/components/common/brand";
import { UserAvatar } from "@/components/common/user-avatar";
import { Kbd } from "@/components/ui/kbd";
import { Separator } from "@/components/ui/separator";
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import { useAuth } from "@/contexts/auth-context";
import type { User } from "@/lib/api";
import { cn } from "@/lib/utils";

interface Crumb {
  label: string;
  href?: string;
}

interface NavItem {
  href: string;
  label: string;
}

interface AppShellProps {
  title: string;
  description?: string;
  breadcrumbs?: Crumb[];
  actions?: ReactNode;
  children: ReactNode;
}

const PRIMARY_NAV: NavItem[] = [
  { href: "/dashboard", label: "Channels" },
  { href: "/workflows", label: "AI workflows" },
];

const ADMIN_NAV: NavItem[] = [
  { href: "/admin/users", label: "Users" },
  { href: "/admin/roles", label: "Roles" },
  { href: "/admin/permissions", label: "Permissions" },
  { href: "/admin/knowledge", label: "Knowledge base" },
];

function isActive(pathname: string, href: string): boolean {
  return pathname === href || pathname.startsWith(`${href}/`);
}

function navigationItems(
  canAdminister: boolean,
  canReadKnowledge: boolean,
  canUseTickets: boolean,
): NavItem[] {
  return [
    ...PRIMARY_NAV,
    ...(canUseTickets ? [{ href: "/tickets", label: "Support tickets" }] : []),
    ...(canAdminister ? ADMIN_NAV.slice(0, 3) : []),
    ...(canReadKnowledge
      ? [{ href: "/admin/knowledge", label: "Knowledge base" }]
      : []),
  ];
}

const FOOTER_LABELS = new Map<string, string>([
  ["/dashboard", "Browse channels"],
  ["/workflows", "Explore AI workflows"],
  ["/tickets", "View support tickets"],
  ["/admin/users", "Manage users"],
  ["/admin/roles", "Manage roles"],
  ["/admin/permissions", "Review permissions"],
  ["/admin/knowledge", "Manage knowledge base"],
]);

function footerLabel(href: string): string {
  return FOOTER_LABELS.get(href) ?? href;
}

/**
 * Horizontal navigation links shown on medium and larger screens.
 */
function DesktopNav({
  items,
  pathname,
}: {
  items: NavItem[];
  pathname: string;
}) {
  return (
    <nav className="hidden items-center gap-1 lg:flex">
      {items.map((item) => (
        <Button
          key={item.href}
          asChild
          size="sm"
          variant="ghost"
          className={cn(
            "text-muted-foreground hover:text-foreground",
            isActive(pathname, item.href) &&
              "bg-accent font-medium text-accent-foreground hover:bg-accent",
          )}
        >
          <Link href={item.href}>{item.label}</Link>
        </Button>
      ))}
    </nav>
  );
}

/**
 * Vertical navigation links shown inside the mobile menu sheet.
 */
function MobileNav({
  items,
  pathname,
  onNavigate,
}: {
  items: NavItem[];
  pathname: string;
  onNavigate: () => void;
}) {
  return (
    <nav className="flex flex-col gap-1 px-4">
      {items.map((item) => (
        <Button
          key={item.href}
          asChild
          variant={isActive(pathname, item.href) ? "secondary" : "ghost"}
          className="justify-start"
          onClick={onNavigate}
        >
          <Link href={item.href}>{item.label}</Link>
        </Button>
      ))}
    </nav>
  );
}

/**
 * Breadcrumb trail. The last crumb is shown as plain text, and crumbs without
 * an href are shown as plain text too.
 */
function Crumbs({ crumbs }: { crumbs: Crumb[] }) {
  return (
    <Breadcrumb>
      <BreadcrumbList>
        {crumbs.map((crumb, index) => {
          const last = index === crumbs.length - 1;
          return (
            <Fragment key={`${crumb.label}-${index}`}>
              {index > 0 ? <BreadcrumbSeparator /> : null}
              <BreadcrumbItem>
                {last || !crumb.href ? (
                  <BreadcrumbPage>{crumb.label}</BreadcrumbPage>
                ) : (
                  <BreadcrumbLink asChild>
                    <Link href={crumb.href}>{crumb.label}</Link>
                  </BreadcrumbLink>
                )}
              </BreadcrumbItem>
            </Fragment>
          );
        })}
      </BreadcrumbList>
    </Breadcrumb>
  );
}

/**
 * Avatar button that opens the account menu with the user's details, a link
 * to the account page, and a sign-out item.
 */
function AccountMenu({
  user,
  onSignOut,
}: {
  user: User | null;
  onSignOut: () => void;
}) {
  return (
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button
          variant="ghost"
          size="icon"
          className="rounded-full"
          aria-label="Account menu"
        >
          <UserAvatar name={user?.name ?? "?"} />
        </Button>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end" className="w-56">
        <DropdownMenuLabel className="font-normal">
          <p className="text-sm font-medium">{user?.name}</p>
          <p className="truncate text-xs text-muted-foreground">
            {user?.email}
          </p>
        </DropdownMenuLabel>
        <DropdownMenuSeparator />
        <DropdownMenuItem asChild>
          <Link href="/account">
            <UserRound />
            Account
          </Link>
        </DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuItem onSelect={onSignOut}>
          <LogOut />
          Sign out
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  );
}

/**
 * Shared page frame with the top navigation, account menu, optional
 * breadcrumbs, and a page heading. Admin links appear only for users who can
 * read users, roles, or permissions.
 */
export function AppShell({
  title,
  description,
  breadcrumbs,
  actions,
  children,
}: AppShellProps) {
  const router = useRouter();
  const { user, token, logout, can } = useAuth();
  const [menuOpen, setMenuOpen] = useState(false);
  const [shortcutsOpen, setShortcutsOpen] = useState(false);
  const openShortcuts = useCallback(() => {
    setShortcutsOpen(true);
  }, []);
  const canAdminister =
    can("users:read") || can("roles:read") || can("permissions:read");
  const navItems = navigationItems(
    canAdminister,
    can("knowledge_sources:read"),
    can("tickets:read") || can("tickets:create"),
  );

  async function handleSignOut() {
    await logout();
    await router.replace("/login");
  }

  return (
    <TooltipProvider>
      <div className="flex min-h-screen flex-col bg-background">
        <header className="sticky top-0 z-30 border-b bg-background/80 backdrop-blur supports-backdrop-filter:bg-background/60">
          <div className="mx-auto flex h-14 max-w-6xl items-center gap-3 px-4 sm:gap-6 sm:px-6">
            <Brand href="/dashboard" />

            <DesktopNav items={navItems} pathname={router.pathname} />

            <div className="ml-auto flex items-center gap-2">
              <CommandMenu
                token={token}
                links={navItems}
                onOpenShortcuts={openShortcuts}
              />
              <Sheet open={menuOpen} onOpenChange={setMenuOpen}>
                <SheetTrigger asChild>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="lg:hidden"
                    aria-label="Open navigation"
                  >
                    <Menu />
                  </Button>
                </SheetTrigger>
                <SheetContent side="left">
                  <SheetHeader>
                    <SheetTitle>Ignite</SheetTitle>
                    <SheetDescription>Navigate the workspace.</SheetDescription>
                  </SheetHeader>
                  <MobileNav
                    items={navItems}
                    pathname={router.pathname}
                    onNavigate={() => {
                      setMenuOpen(false);
                    }}
                  />
                </SheetContent>
              </Sheet>

              <Separator
                orientation="vertical"
                className="mx-1 my-auto hidden h-5 sm:block"
              />
              <Tooltip>
                <TooltipTrigger asChild>
                  <span>
                    <AccountMenu
                      user={user}
                      onSignOut={() => void handleSignOut()}
                    />
                  </span>
                </TooltipTrigger>
                <TooltipContent>{user?.name ?? "Account"}</TooltipContent>
              </Tooltip>
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 space-y-6 px-4 py-6 sm:space-y-8 sm:px-6 sm:py-8 lg:py-10">
          <div className="space-y-4">
            {breadcrumbs && breadcrumbs.length > 0 ? (
              <Crumbs crumbs={breadcrumbs} />
            ) : null}

            <div className="flex flex-wrap items-end justify-between gap-4">
              <div className="space-y-1">
                <h1 className="text-3xl font-semibold tracking-tight">
                  {title}
                </h1>
                {description ? (
                  <p className="max-w-2xl text-sm text-muted-foreground">
                    {description}
                  </p>
                ) : null}
              </div>
              {actions ? (
                <div className="flex items-center gap-2">{actions}</div>
              ) : null}
            </div>
          </div>
          {children}
        </main>

        <footer className="border-t bg-muted/20">
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <div className="grid gap-9 py-9 sm:grid-cols-2 lg:grid-cols-[1.4fr_1fr_1fr] lg:gap-12 lg:py-11">
              <div className="space-y-3">
                <Brand href="/dashboard" />
                <p className="max-w-sm text-sm leading-6 text-muted-foreground">
                  One workspace for thoughtful conversations, customer support,
                  and the tools that help your team do its best work.
                </p>
                <Link
                  href="/dashboard"
                  className="inline-flex items-center gap-1 text-sm font-medium text-primary hover:underline focus-visible:rounded-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                >
                  Find your team in channels
                  <ArrowUpRight aria-hidden="true" className="size-4" />
                </Link>
              </div>

              <div className="space-y-3">
                <h2 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  Workspace
                </h2>
                <nav
                  aria-label="Workspace footer"
                  className="flex flex-col items-start gap-2"
                >
                  {navItems.map((item) => (
                    <Link
                      key={item.href}
                      href={item.href}
                      className="text-sm text-muted-foreground transition-colors hover:text-foreground focus-visible:rounded-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                    >
                      {footerLabel(item.href)}
                    </Link>
                  ))}
                </nav>
              </div>

              <div className="space-y-3">
                <h2 className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">
                  Help &amp; account
                </h2>
                <Link
                  href="/account"
                  className="block w-fit text-sm text-muted-foreground transition-colors hover:text-foreground focus-visible:rounded-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                >
                  Account settings
                </Link>
                <Button
                  variant="outline"
                  size="sm"
                  className="mt-1 gap-2 bg-background"
                  onClick={openShortcuts}
                >
                  <Keyboard aria-hidden="true" />
                  Keyboard shortcuts
                  <Kbd>?</Kbd>
                </Button>
                <p className="text-xs leading-5 text-muted-foreground">
                  Jump between pages with <Kbd className="mx-0.5">⌘K</Kbd> or
                  press <Kbd className="mx-0.5">?</Kbd> for help.
                </p>
              </div>
            </div>

            <div className="flex flex-col gap-2 border-t py-4 text-xs text-muted-foreground sm:flex-row sm:items-center sm:justify-between">
              <p>
                © {new Date().getFullYear()} Ignite. Made for better teamwork.
              </p>
              <p>Keep the conversation moving.</p>
            </div>
          </div>
        </footer>
      </div>
      <ShortcutsDialog open={shortcutsOpen} onOpenChange={setShortcutsOpen} />
    </TooltipProvider>
  );
}
