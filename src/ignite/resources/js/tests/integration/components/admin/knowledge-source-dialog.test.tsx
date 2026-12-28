import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { describe, expect, it, vi } from "vitest";
import { KnowledgeSourceDialog } from "@/components/admin/knowledge-source-dialog";
import { Toaster } from "@/components/ui/sonner";
import type { KnowledgeSource } from "@/lib/api";
import { apiUrl, errorBody, jsonHandler } from "../../../support/api";
import { server } from "../../../support/server";
import { TOKEN } from "../../../support/session";
import { readBody } from "../../pages/helpers/render-page";

const source: KnowledgeSource = {
  id: 9,
  knowledge_base_id: 1,
  name: "Refund policy",
  source_type: "manual",
  status: "ready",
  content_type: "text/markdown",
  origin_uri: null,
  version: 1,
  checksum: "a".repeat(64),
  enabled: true,
  last_synced_at: null,
  ingestion_error: null,
  document_count: 1,
  created_at: "2026-01-02T03:04:05.000Z",
  updated_at: "2026-01-02T03:04:05.000Z",
};

function renderDialog(existing?: KnowledgeSource) {
  const onSaved = vi.fn();
  render(
    <>
      <KnowledgeSourceDialog
        token={TOKEN}
        source={existing}
        onSaved={onSaved}
        trigger={<button type="button">Open source dialog</button>}
      />
      <Toaster />
    </>,
  );
  return { onSaved };
}

async function openDialog() {
  await userEvent.click(
    screen.getByRole("button", { name: "Open source dialog" }),
  );
  return screen.findByRole("dialog");
}

async function chooseSourceType(label: string) {
  await userEvent.click(screen.getByRole("combobox", { name: "Source type" }));
  await userEvent.click(await screen.findByRole("option", { name: label }));
}

describe("KnowledgeSourceDialog", () => {
  it("registers manual text and reports success", async () => {
    let body: unknown;
    server.use(
      http.post(apiUrl("/v1/knowledge/sources"), async ({ request }) => {
        body = await readBody(request);
        return HttpResponse.json(source, { status: 201 });
      }),
    );
    const { onSaved } = renderDialog();
    const dialog = await openDialog();
    expect(dialog).toHaveAccessibleName("Register a knowledge source");
    expect(
      screen.getByText(
        "Register approved text or an explicit URL. URLs are not fetched until ingestion runs.",
      ),
    ).toBeInTheDocument();
    const submit = within(dialog).getByRole("button", {
      name: "Register source",
    });
    expect(submit).toBeDisabled();
    await userEvent.type(screen.getByLabelText("Name"), " Refund policy ");
    await userEvent.type(
      screen.getByLabelText("Content"),
      "Refunds within 30 days.",
    );
    expect(submit).toBeEnabled();
    await userEvent.click(submit);

    expect(
      (await screen.findAllByText("Knowledge source registered"))[0],
    ).toBeVisible();
    expect(body).toEqual({
      name: "Refund policy",
      source_type: "manual",
      content: "Refunds within 30 days.",
      content_type: "text/markdown",
    });
    expect(onSaved).toHaveBeenCalledTimes(1);
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
  });

  it("registers an explicit URL without trying to fetch it", async () => {
    let body: unknown;
    server.use(
      http.post(apiUrl("/v1/knowledge/sources"), async ({ request }) => {
        body = await readBody(request);
        return HttpResponse.json({ ...source, source_type: "url" }, {
          status: 201,
        });
      }),
    );
    renderDialog();
    const dialog = await openDialog();
    const submit = within(dialog).getByRole("button", {
      name: "Register source",
    });
    await userEvent.type(screen.getByLabelText("Name"), "Help center");
    await chooseSourceType("Registered URL");

    expect(screen.queryByLabelText("Content")).not.toBeInTheDocument();
    expect(submit).toBeDisabled();
    await userEvent.type(
      screen.getByLabelText("HTTP(S) URL"),
      "https://docs.example.test/help",
    );
    await userEvent.click(submit);

    expect(
      (await screen.findAllByText("Knowledge source registered"))[0],
    ).toBeVisible();
    expect(body).toEqual({
      name: "Help center",
      source_type: "url",
      origin_uri: "https://docs.example.test/help",
    });
  });

  it("loads supported files", async () => {
    let body: unknown;
    server.use(
      http.post(apiUrl("/v1/knowledge/sources"), async ({ request }) => {
        body = await readBody(request);
        return HttpResponse.json(source, { status: 201 });
      }),
    );
    renderDialog();
    await openDialog();
    await chooseSourceType("Text or Markdown file");
    const upload = screen.getByLabelText("Text or Markdown file");
    await userEvent.upload(
      upload,
      new File(["# Approved guide"], "guide.md", {
        type: "text/markdown",
      }),
    );

    expect(screen.getByLabelText("Name")).toHaveValue("guide.md");
    expect(screen.getByLabelText("Content")).toHaveValue("# Approved guide");
    expect(screen.getByRole("button", { name: "Register source" })).toBeEnabled();
    await userEvent.click(
      screen.getByRole("button", { name: "Register source" }),
    );
    expect(
      (await screen.findAllByText("Knowledge source registered"))[0],
    ).toBeVisible();
    expect(body).toEqual({
      name: "guide.md",
      source_type: "upload",
      content: "# Approved guide",
      content_type: "text/markdown",
      origin_uri: "guide.md",
    });

  });

  it("rejects files over one megabyte", async () => {
    renderDialog();
    await openDialog();
    await chooseSourceType("Text or Markdown file");
    await userEvent.upload(
      screen.getByLabelText("Text or Markdown file"),
      new File(["x".repeat(1_000_001)], "large.txt", {
        type: "text/plain",
      }),
    );
    expect(
      await screen.findByText("Text files must be 1 MB or smaller."),
    ).toBeVisible();
    expect(screen.getByLabelText("Name")).toHaveValue("");
  });

  it("edits source metadata or content", async () => {
    let body: unknown;
    server.use(
      http.put(apiUrl("/v1/knowledge/sources/9"), async ({ request }) => {
        body = await readBody(request);
        return HttpResponse.json(source);
      }),
    );
    const { onSaved } = renderDialog(source);
    const dialog = await openDialog();
    expect(dialog).toHaveAccessibleName("Edit knowledge source");
    expect(screen.queryByLabelText("Source type")).not.toBeInTheDocument();
    expect(screen.getByLabelText("Name")).toHaveValue(source.name);
    expect(
      screen.getByLabelText("New text version (optional)"),
    ).not.toBeRequired();
    await userEvent.clear(screen.getByLabelText("Name"));
    await userEvent.type(screen.getByLabelText("Name"), "Refund policy v2");
    await userEvent.type(
      screen.getByLabelText("New text version (optional)"),
      "Updated rules.",
    );
    await userEvent.click(screen.getByRole("button", { name: "Save source" }));

    expect(await screen.findByText("Knowledge source updated")).toBeVisible();
    expect(body).toEqual({
      name: "Refund policy v2",
      content: "Updated rules.",
      content_type: "text/markdown",
    });
    expect(onSaved).toHaveBeenCalledTimes(1);
  });

  it("keeps the dialog open and reports an API error", async () => {
    server.use(
      jsonHandler(
        "put",
        "/v1/knowledge/sources/9",
        errorBody("conflict", "This source could not be saved."),
        409,
      ),
    );
    renderDialog(source);
    await openDialog();
    await userEvent.clear(screen.getByLabelText("Name"));
    await userEvent.type(screen.getByLabelText("Name"), "Another name");
    await userEvent.click(screen.getByRole("button", { name: "Save source" }));
    expect(await screen.findByText("This source could not be saved.")).toBeVisible();
    expect(screen.getByRole("dialog")).toBeInTheDocument();
  });
});
