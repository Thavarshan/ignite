import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";
import { knowledgeApi } from "@/lib/api/knowledge";
import type {
  KnowledgeBase,
  KnowledgeDocument,
  KnowledgeSource,
} from "@/lib/api";
import { apiUrl } from "../../../support/api";
import { server } from "../../../support/server";
import { capture, type CapturedRequest } from "./request-capture";

const base: KnowledgeBase = {
  id: 1,
  name: "Support knowledge",
  description: null,
};

const source: KnowledgeSource = {
  id: 9,
  knowledge_base_id: 1,
  name: "Handbook",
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

const document: KnowledgeDocument = {
  id: 10,
  source_id: source.id,
  title: "Handbook",
  content: "Approved text",
  content_type: "text/markdown",
  origin_uri: null,
  version: 1,
  checksum: "a".repeat(64),
  metadata: { source_type: "manual" },
  processed_at: null,
  created_at: "2026-01-02T03:04:05.000Z",
  updated_at: "2026-01-02T03:04:05.000Z",
};

describe("knowledgeApi", () => {
  it("gets and updates the application knowledge base", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/knowledge/base"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(base);
      }),
      http.put(apiUrl("/v1/knowledge/base"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json({ ...base, name: "Updated" });
      }),
    );

    await expect(knowledgeApi.base("tok")).resolves.toEqual(base);
    await expect(
      knowledgeApi.updateBase("tok", { name: "Updated", description: null }),
    ).resolves.toEqual({ ...base, name: "Updated" });
    expect(seen.map(({ method, body }) => ({ method, body })))
      .toEqual([
        {
          method: "GET",
          body: undefined,
        },
        {
          method: "PUT",
          body: { name: "Updated", description: null },
        },
      ]);
    expect(seen.every(({ headers }) => headers.authorization === "Bearer tok"))
      .toBe(true);
  });

  it("lists, creates, updates, enables, refreshes, and removes sources", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(apiUrl("/v1/knowledge/sources"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json({ data: [source] });
      }),
      http.post(apiUrl("/v1/knowledge/sources"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(source, { status: 201 });
      }),
      http.put(apiUrl("/v1/knowledge/sources/9"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(source);
      }),
      http.put(
        apiUrl("/v1/knowledge/sources/9/enabled"),
        async ({ request }) => {
          seen.push(await capture(request));
          return HttpResponse.json(source);
        },
      ),
      http.post(apiUrl("/v1/knowledge/sources/9/refresh"), async ({ request }) => {
        seen.push(await capture(request));
        return HttpResponse.json(source, { status: 202 });
      }),
      http.delete(apiUrl("/v1/knowledge/sources/9"), async ({ request }) => {
        seen.push(await capture(request));
        return new HttpResponse(null, { status: 204 });
      }),
    );

    await expect(knowledgeApi.sources("tok")).resolves.toEqual({
      data: [source],
    });
    await expect(
      knowledgeApi.createSource("tok", {
        name: source.name,
        source_type: "manual",
        content: "Approved text",
      }),
    ).resolves.toEqual(source);
    await expect(
      knowledgeApi.updateSource("tok", source.id, { name: "Edited" }),
    ).resolves.toEqual(source);
    await expect(
      knowledgeApi.setEnabled("tok", source.id, false),
    ).resolves.toEqual(source);
    await expect(knowledgeApi.refresh("tok", source.id)).resolves.toEqual(
      source,
    );
    await expect(knowledgeApi.remove("tok", source.id)).resolves.toBeUndefined();

    expect(seen.map((request) => request.method)).toEqual([
      "GET",
      "POST",
      "PUT",
      "PUT",
      "POST",
      "DELETE",
    ]);
    expect(seen.every((request) => request.headers.authorization === "Bearer tok"))
      .toBe(true);
    expect(seen[1].body).toMatchObject({
      name: source.name,
      source_type: "manual",
      content: "Approved text",
    });
    expect(seen[3].body).toEqual({ enabled: false });
  });

  it("gets retained documents for a source", async () => {
    const seen: CapturedRequest[] = [];
    server.use(
      http.get(
        apiUrl("/v1/knowledge/sources/9/documents"),
        async ({ request }) => {
          seen.push(await capture(request));
          return HttpResponse.json({ data: [document] });
        },
      ),
    );

    await expect(knowledgeApi.documents("tok", source.id)).resolves.toEqual({
      data: [document],
    });
    expect(seen[0]).toMatchObject({
      method: "GET",
      path: "/v1/knowledge/sources/9/documents",
      headers: { authorization: "Bearer tok" },
    });
  });
});
