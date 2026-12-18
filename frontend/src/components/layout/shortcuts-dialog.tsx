import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Kbd } from "@/components/ui/kbd";

const SHORTCUTS = [
  { keys: ["⌘", "K"], label: "Open the jump menu" },
  { keys: ["?"], label: "Show these shortcuts" },
  { keys: ["⌘", "Enter"], label: "Post a reply or run a workflow" },
  { keys: ["Esc"], label: "Close a dialog or menu" },
];

interface ShortcutsDialogProps {
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

/**
 * Dialog listing the keyboard shortcuts. On Windows and Linux, Ctrl stands in
 * for the Command key.
 */
export function ShortcutsDialog({ open, onOpenChange }: ShortcutsDialogProps) {
  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-sm">
        <DialogHeader>
          <DialogTitle>Keyboard shortcuts</DialogTitle>
          <DialogDescription>
            Ctrl works in place of ⌘ on Windows and Linux.
          </DialogDescription>
        </DialogHeader>
        <dl className="space-y-3">
          {SHORTCUTS.map((shortcut) => (
            <div
              key={shortcut.label}
              className="flex items-center justify-between gap-4 text-sm"
            >
              <dt>{shortcut.label}</dt>
              <dd className="flex gap-1">
                {shortcut.keys.map((key) => (
                  <Kbd key={key}>{key}</Kbd>
                ))}
              </dd>
            </div>
          ))}
        </dl>
      </DialogContent>
    </Dialog>
  );
}
