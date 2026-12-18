import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { afterEach } from "vitest";
import { Toaster, toast } from "sonner";

afterEach(() => {
  toast.dismiss();
});

/**
 * Renders the component next to a toaster so tests can read the messages the
 * component shows. Toasts live in a module-level store, so they are cleared
 * after each test.
 */
export function renderWithToaster(ui: ReactElement) {
  return render(
    <>
      {ui}
      <Toaster />
    </>,
  );
}

/**
 * A promise that the test resolves by hand, used to hold a request open while
 * the test checks the pending state.
 */
export function deferred() {
  let resolve: () => void = () => undefined;
  const promise = new Promise<void>((done) => {
    resolve = done;
  });
  return { promise, resolve };
}

/**
 * Reads the JSON body of a request sent to a mocked endpoint.
 */
export async function readBody(request: Request): Promise<unknown> {
  return (await request.json()) as unknown;
}
