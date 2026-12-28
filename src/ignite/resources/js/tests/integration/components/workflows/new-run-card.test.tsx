import { fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeAll, describe, expect, it, vi } from "vitest";
import {
  DEFAULT_MODEL,
  NewRunCard,
  type WorkflowDraft,
} from "@/components/workflows/new-run-card";
import type { ApiResource } from "@/hooks/use-api-resource";
import type { ModelCatalog } from "@/lib/api";

const catalog: ModelCatalog = {
  default: "gpt-test",
  data: [
    { id: "gpt-test", name: "GPT Test", provider: "openai" },
    { id: "claude-test", name: "Claude Test", provider: "anthropic" },
  ],
};

function loaded(data: ModelCatalog = catalog): ApiResource<ModelCatalog> {
  return { data, error: undefined, loading: false, reload: vi.fn() };
}

function renderCard(props: Partial<Parameters<typeof NewRunCard>[0]> = {}) {
  const onSubmit = vi.fn<(draft: WorkflowDraft) => Promise<void>>(() =>
    Promise.resolve(),
  );
  render(
    <NewRunCard
      models={loaded()}
      submitting={false}
      onSubmit={onSubmit}
      {...props}
    />,
  );
  return { onSubmit };
}

beforeAll(() => {
  Element.prototype.hasPointerCapture = () => false;
  Element.prototype.releasePointerCapture = () => undefined;
  Element.prototype.scrollIntoView = () => undefined;
});

describe("NewRunCard", () => {
  it("fills the prompt from an example", async () => {
    renderCard();

    const example = screen.getByRole("button", {
      name: "Summarise the open threads in the support channel.",
    });
    expect(example).toHaveClass(
      "h-auto",
      "w-full",
      "justify-start",
      "whitespace-normal",
    );
    expect(example).not.toHaveClass("truncate");

    await userEvent.click(
      example,
    );

    expect(screen.getByLabelText("Prompt")).toHaveValue(
      "Summarise the open threads in the support channel.",
    );
    expect(screen.getByText("50/4000")).toBeInTheDocument();
  });

  it("runs with Ctrl+Enter", async () => {
    const { onSubmit } = renderCard();

    await userEvent.type(
      screen.getByLabelText("Prompt"),
      "Hello{Control>}{Enter}{/Control}",
    );

    expect(onSubmit).toHaveBeenCalledWith({
      prompt: "Hello",
      model: DEFAULT_MODEL,
    });
  });

  it("keeps optional workflow metadata collapsed until requested", async () => {
    renderCard();

    const advancedOptions = screen.getByText("Advanced options").closest(
      "details",
    );
    expect(advancedOptions).not.toHaveAttribute("open");

    await userEvent.click(screen.getByText("Advanced options"));
    expect(advancedOptions).toHaveAttribute("open");
    expect(screen.getByLabelText("Prompt version")).toBeVisible();
    expect(screen.getByLabelText("Structured context (JSON)")).toBeVisible();
  });

  it("submits the prompt with the default model", async () => {
    const { onSubmit } = renderCard();

    await userEvent.type(
      screen.getByLabelText("Prompt"),
      "Summarise the open threads.",
    );
    await userEvent.click(screen.getByRole("button", { name: "Run workflow" }));

    expect(onSubmit).toHaveBeenCalledWith({
      prompt: "Summarise the open threads.",
      model: DEFAULT_MODEL,
    });
  });

  it("keeps submit disabled until the prompt has text", async () => {
    const { onSubmit } = renderCard();
    const submit = screen.getByRole("button", { name: "Run workflow" });
    expect(submit).toBeDisabled();

    await userEvent.type(screen.getByLabelText("Prompt"), "   ");
    expect(submit).toBeDisabled();

    await userEvent.type(screen.getByLabelText("Prompt"), "Hi");
    expect(submit).toBeEnabled();
    await userEvent.click(submit);
    expect(onSubmit).toHaveBeenCalledWith({
      prompt: "   Hi",
      model: DEFAULT_MODEL,
    });
  });

  it("sends the model the user picks from the catalog", async () => {
    const { onSubmit } = renderCard();

    await userEvent.click(screen.getByRole("combobox", { name: "Model" }));
    const listbox = await screen.findByRole("listbox");
    expect(
      within(listbox).getByRole("option", { name: "Default (gpt-test)" }),
    ).toBeInTheDocument();
    await userEvent.click(
      within(listbox).getByRole("option", { name: "Claude Test" }),
    );
    expect(screen.getByRole("combobox", { name: "Model" })).toHaveTextContent(
      "Claude Test",
    );

    await userEvent.type(screen.getByLabelText("Prompt"), "Hello");
    await userEvent.click(screen.getByRole("button", { name: "Run workflow" }));

    expect(onSubmit).toHaveBeenCalledWith({
      prompt: "Hello",
      model: "claude-test",
    });
  });

  it("labels the default option without a model name when the catalog has no default", async () => {
    renderCard({ models: loaded({ default: null, data: catalog.data }) });

    await userEvent.click(screen.getByRole("combobox", { name: "Model" }));
    const listbox = await screen.findByRole("listbox");
    expect(
      within(listbox).getByRole("option", { name: "Default" }),
    ).toBeInTheDocument();
  });

  it("shows the load error with a way to try again", async () => {
    const reload = vi.fn();
    renderCard({
      models: {
        data: undefined,
        error: new Error("Models are offline."),
        loading: false,
        reload,
      },
    });

    expect(screen.getByText("Models are offline.")).toBeInTheDocument();
    expect(
      screen.queryByRole("combobox", { name: "Model" }),
    ).not.toBeInTheDocument();

    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(reload).toHaveBeenCalledTimes(1);
  });

  it("shows a placeholder while the models are first loading", () => {
    renderCard({
      models: {
        data: undefined,
        error: undefined,
        loading: true,
        reload: vi.fn(),
      },
    });

    expect(
      screen.queryByRole("combobox", { name: "Model" }),
    ).not.toBeInTheDocument();
    expect(screen.getByLabelText("Prompt")).toBeInTheDocument();
  });

  it("keeps the current catalog visible while it reloads", () => {
    renderCard({
      models: {
        data: catalog,
        error: undefined,
        loading: true,
        reload: vi.fn(),
      },
    });

    expect(screen.getByRole("combobox", { name: "Model" })).toBeInTheDocument();
  });

  it("disables submit and shows a spinner while a run is starting", () => {
    renderCard({ submitting: true });

    const submit = screen.getByRole("button", { name: "Run workflow" });
    expect(submit).toBeDisabled();
    expect(submit.querySelector(".animate-spin")).not.toBeNull();
  });

  it.each([
    ["not-json", "Enter valid JSON for structured context."],
    ["[]", "Structured context must be a JSON object."],
  ])("rejects invalid structured context %s", async (value, message) => {
    const { onSubmit } = renderCard();
    await userEvent.click(screen.getByText("Advanced options"));
    fireEvent.change(screen.getByLabelText("Structured context (JSON)"), {
      target: { value },
    });
    await userEvent.type(screen.getByLabelText("Prompt"), "Check the context");
    await userEvent.click(screen.getByRole("button", { name: "Run workflow" }));

    expect(await screen.findByText(message)).toBeVisible();
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("shows ticket lookup errors and lets users retry", async () => {
    const reload = vi.fn();
    renderCard({
      tickets: {
        data: undefined,
        error: new Error("Tickets are offline."),
        loading: false,
        reload,
      },
    });

    await userEvent.click(screen.getByText("Advanced options"));
    expect(screen.getByText("Tickets are offline.")).toBeVisible();
    await userEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(reload).toHaveBeenCalledOnce();
  });

  it("allows a run to be submitted without linking a ticket", async () => {
    const { onSubmit } = renderCard({
      tickets: {
        data: { data: [] },
        error: undefined,
        loading: false,
        reload: vi.fn(),
      },
    });

    await userEvent.click(screen.getByText("Advanced options"));
    await userEvent.click(
      screen.getByRole("combobox", { name: "Link to a visible ticket" }),
    );
    await userEvent.click(
      await screen.findByRole("option", { name: "No ticket linked" }),
    );
    await userEvent.type(screen.getByLabelText("Prompt"), "No ticket context");
    await userEvent.click(screen.getByRole("button", { name: "Run workflow" }));

    expect(onSubmit).toHaveBeenCalledWith({
      prompt: "No ticket context",
      model: DEFAULT_MODEL,
    });
  });
});
