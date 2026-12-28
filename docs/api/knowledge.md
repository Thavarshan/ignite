# Knowledge base endpoints

Ignite keeps one application-level knowledge base. It is intentionally
single-tenant: knowledge records do not contain workspace or tenant IDs.
Access uses the existing role and permission system.

The admin UI is available at `/admin/knowledge`. All API routes require a
bearer token and enforce the matching permission before reading or changing
records.

## Knowledge-base metadata

| Method | Path | Permission | Purpose |
| --- | --- | --- | --- |
| `GET` | `/v1/knowledge/base` | `knowledge_bases:read` | Read name and description |
| `PUT` | `/v1/knowledge/base` | `knowledge_bases:update` | Update name and description |

Example update:

```json
{
  "name": "Support knowledge",
  "description": "Approved product and policy material for support answers."
}
```

The base has a stable identifier of `1`; it cannot be created or deleted
through the API.

## Sources

| Method | Path | Permission | Purpose |
| --- | --- | --- | --- |
| `GET` | `/v1/knowledge/sources` | `knowledge_sources:read` | List source summaries |
| `POST` | `/v1/knowledge/sources` | `knowledge_sources:create` | Register a source |
| `GET` | `/v1/knowledge/sources/{source_id}` | `knowledge_sources:read` | Read source metadata |
| `PUT` | `/v1/knowledge/sources/{source_id}` | `knowledge_sources:update` | Update metadata or content |
| `PUT` | `/v1/knowledge/sources/{source_id}/enabled` | `knowledge_sources:update` | Enable or disable |
| `POST` | `/v1/knowledge/sources/{source_id}/refresh` | `knowledge_sources:update` | Mark pending for refresh |
| `DELETE` | `/v1/knowledge/sources/{source_id}` | `knowledge_sources:delete` | Delete source and snapshots |

Manual text and Markdown sources require non-empty `content`:

```json
{
  "name": "Refund policy",
  "source_type": "manual",
  "content_type": "text/markdown",
  "content": "# Refunds\nRefunds are available within 30 days."
}
```

Text file uploads are read as UTF-8 text by the browser and sent in the same
JSON `content` field. Only plain text and Markdown are accepted in this
initial management release; binary extraction is part of ingestion processing.

URL sources must be explicitly registered with an HTTP(S) `origin_uri`. Ignite
does not crawl arbitrary public pages during registration. A new URL source
starts in `pending` state and has no document snapshot until a processing
worker ingests it.

Changing source text creates a new version with a SHA-256 checksum. Re-saving
content whose checksum already exists for that source does not create another
document row. Source summaries include `version`, `checksum`, `enabled`,
`status`, `last_synced_at`, `ingestion_error`, and `document_count`.

The refresh route marks the source `pending` and clears a prior safe error.
Durable dispatch, URL loading, retries, chunk retirement, and terminal
processing errors are handled by the ingestion pipeline. Until that worker is
installed, the pending status records that refresh is needed; it does not fetch
the URL itself.

## Document provenance and deletion

`GET /v1/knowledge/sources/{source_id}/documents` returns retained snapshots
with their source ID, title, content, content type, origin URI, version,
checksum, metadata, and processing timestamps. Each source/checksum pair is
unique, so repeating the same content is idempotent.

Deleting a source cascades to its document snapshots. Future chunks,
embeddings, and retrieval caches must follow the source ownership and be
removed by the ingestion/retrieval layers when those records are introduced.
No workspace-specific visibility model is added; administrators manage
sources, while agents receive read access through the default RBAC grants.
Customer accounts do not receive source access by default.
