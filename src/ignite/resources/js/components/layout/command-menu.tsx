import { useEffect, useState } from "react";
import { useRouter } from "@/lib/router";
import { Hash, Keyboard, Search } from "lucide-react";
import { ShortcutsDialog } from "@/components/layout/shortcuts-dialog";
import { Button } from "@/components/ui/button";
import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from "@/components/ui/command";
import { Kbd } from "@/components/ui/kbd";
import { useApiResource } from "@/hooks/use-api-resource";
import { channelsApi } from "@/lib/api";

interface CommandMenuProps {
  token: string | null;
  links: { href: string; label: string }[];
}

function isTyping(target: EventTarget | null): boolean {
  const element = target as HTMLElement | null;
  return (
    element?.isContentEditable === true ||
    ["INPUT", "TEXTAREA", "SELECT"].includes(element?.tagName ?? "")
  );
}

function isHelpKey(event: KeyboardEvent): boolean {
  return (
    event.key === "?" &&
    !event.metaKey &&
    !event.ctrlKey &&
    !isTyping(event.target)
  );
}

/**
 * Quick-jump palette opened from the header or with Ctrl/Cmd+K. It lists the
 * main pages and the channels, and loads the channels only once it is opened.
 */
export function CommandMenu({ token, links }: CommandMenuProps) {
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const [helpOpen, setHelpOpen] = useState(false);
  const channels = useApiResource(
    open && token ? `command-channels:${token}` : null,
    () => channelsApi.list(token ?? "", { limit: 100 }),
  );

  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      if (event.key.toLowerCase() === "k" && (event.metaKey || event.ctrlKey)) {
        event.preventDefault();
        setOpen((current) => !current);
        return;
      }
      if (isHelpKey(event)) {
        setHelpOpen(true);
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
    };
  }, []);

  function go(href: string) {
    setOpen(false);
    void router.push(href);
  }

  return (
    <>
      <Button
        variant="outline"
        size="sm"
        className="hidden w-52 justify-start gap-2 text-muted-foreground sm:flex"
        onClick={() => {
          setOpen(true);
        }}
      >
        <Search />
        <span className="flex-1 text-left font-normal">Jump to…</span>
        <Kbd>⌘K</Kbd>
      </Button>
      <Button
        variant="ghost"
        size="icon"
        className="sm:hidden"
        aria-label="Search"
        onClick={() => {
          setOpen(true);
        }}
      >
        <Search />
      </Button>
      <CommandDialog
        open={open}
        onOpenChange={setOpen}
        title="Jump to"
        description="Search pages and channels."
      >
        <CommandInput placeholder="Search pages and channels…" />
        <CommandList>
          <CommandEmpty>
            {channels.loading ? "Loading…" : "Nothing found."}
          </CommandEmpty>
          <CommandGroup heading="Pages">
            {links.map((link) => (
              <CommandItem
                key={link.href}
                value={`page ${link.label}`}
                onSelect={() => {
                  go(link.href);
                }}
              >
                {link.label}
              </CommandItem>
            ))}
          </CommandGroup>
          <CommandGroup heading="Help">
            <CommandItem
              value="help keyboard shortcuts"
              onSelect={() => {
                setOpen(false);
                setHelpOpen(true);
              }}
            >
              <Keyboard />
              Keyboard shortcuts
            </CommandItem>
          </CommandGroup>
          {channels.data && channels.data.data.length > 0 ? (
            <CommandGroup heading="Channels">
              {channels.data.data.map((channel) => (
                <CommandItem
                  key={channel.id}
                  value={`channel ${channel.name} ${channel.description ?? ""}`}
                  onSelect={() => {
                    go(`/channels/${channel.slug}`);
                  }}
                >
                  <Hash />
                  {channel.name}
                </CommandItem>
              ))}
            </CommandGroup>
          ) : null}
        </CommandList>
      </CommandDialog>
      <ShortcutsDialog open={helpOpen} onOpenChange={setHelpOpen} />
    </>
  );
}
