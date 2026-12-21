import { render } from "@testing-library/react";
import type { ReactElement } from "react";
import { describe, expect, it, vi } from "vitest";
import { Head, HeadManagerContext, type HeadManager } from "@/lib/head";

describe("Head", () => {
  it("sets the document title and reports elements to the manager", () => {
    const updateHead = vi.fn<(elements: ReactElement[]) => void>();
    const manager: HeadManager = { updateHead };
    render(
      <HeadManagerContext.Provider value={manager}>
        <Head>
          <title>Account · Ignite</title>
          <meta name="description" content="Manage your account" />
          {false}
        </Head>
      </HeadManagerContext.Provider>,
    );

    expect(document.title).toBe("Account · Ignite");
    expect(updateHead).toHaveBeenCalledTimes(1);
    expect(updateHead.mock.calls[0][0]).toHaveLength(2);
    expect(updateHead.mock.calls[0][0][0].type).toBe("title");
  });

  it("ignores a non-string title and works without a manager", () => {
    document.title = "Original";
    render(
      <Head>
        <title>{123}</title>
      </Head>,
    );

    expect(document.title).toBe("Original");
  });

  it("leaves the title unchanged when there is no title element", () => {
    document.title = "Original";
    const updateHead = vi.fn<(elements: ReactElement[]) => void>();
    render(
      <HeadManagerContext.Provider value={{ updateHead }}>
        <Head>
          <meta charSet="utf-8" />
        </Head>
      </HeadManagerContext.Provider>,
    );

    expect(document.title).toBe("Original");
    expect(updateHead).toHaveBeenCalledTimes(1);
  });
});
