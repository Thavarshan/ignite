import { render } from "@testing-library/react";
import type { ReactElement, ReactNode } from "react";
import { HeadManagerContext } from "next/dist/shared/lib/head-manager-context.shared-runtime";
import { AuthProvider } from "@/contexts/auth-context";
import { Toaster } from "@/components/ui/sonner";

type HeadElement = ReactElement<{ children?: unknown }>;

/**
 * Renders a page the way _app does: inside AuthProvider with the toast
 * container. next/head tags are captured so tests can read the document title.
 */
export function renderPage(ui: ReactNode) {
  const titles: string[] = [];
  const headManager = {
    mountedInstances: new Set<unknown>(),
    updateHead: (elements: HeadElement[]) => {
      const title = elements.find((element) => element.type === "title");
      if (typeof title?.props.children === "string") {
        titles.push(title.props.children);
      }
    },
  };

  render(
    <HeadManagerContext.Provider value={headManager}>
      <AuthProvider>
        {ui}
        <Toaster />
      </AuthProvider>
    </HeadManagerContext.Provider>,
  );

  return {
    title: () => titles.at(-1),
  };
}

/**
 * Reads a request body as unknown JSON so tests can assert its exact shape.
 */
export async function readBody(request: Request): Promise<unknown> {
  return (await request.json()) as unknown;
}

/**
 * A promise that stays pending until release is called. Used to hold an API
 * response open so the in-flight UI can be asserted.
 */
export function gate() {
  let open: () => void = () => undefined;
  const promise = new Promise<void>((resolve) => {
    open = () => {
      resolve();
    };
  });
  return {
    promise,
    release: () => {
      open();
    },
  };
}
