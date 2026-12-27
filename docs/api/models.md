# Model endpoints

## List models

```http
GET /v1/models
Authorization: Bearer <token>
```

Return the configured model catalog and the default chat model identifier.
The catalog is read from `src/ignite/config/models.yaml`.

### Response `200 OK`

```json
{
  "default": "gpt-4o-mini",
  "data": [
    {
      "id": "gpt-4o-mini",
      "name": "GPT-4o mini",
      "provider": "openai",
      "capabilities": [
        "chat",
        "structured_output",
        "streaming",
        "tool_calling",
        "vision"
      ],
      "context_window": 128000,
      "parameters": {
        "temperature": null,
        "max_output_tokens": null
      }
    },
    {
      "id": "gpt-4o",
      "name": "GPT-4o",
      "provider": "openai"
    }
  ]
}
```

| Field | Type | Meaning |
| --- | --- | --- |
| `default` | string or null | Identifier used when a workflow omits `model` |
| `data` | array | Catalog entries |
| `data[].id` | string | Identifier accepted by workflow requests |
| `data[].name` | string | Human-readable name |
| `data[].provider` | string | Registered provider adapter identifier |
| `data[].capabilities` | array | Operations supported by this model |
| `data[].context_window` | integer or null | Context size when known |
| `data[].parameters` | object | Non-secret model-specific request settings |

### Errors

| Status | Code | Cause |
| --- | --- | --- |
| `401` | `unauthenticated` | Missing, invalid, or expired token |

## Catalog configuration

```yaml
default: gpt-4o-mini
defaults:
  chat: gpt-4o-mini
  embeddings: text-embedding-3-small
catalog:
  - id: gpt-4o-mini
    name: GPT-4o mini
    provider: openai
    capabilities: [chat, structured_output, streaming, tool_calling, vision]
    context_window: 128000
  - id: gpt-4o
    name: GPT-4o
    provider: openai
    capabilities: [chat, structured_output, streaming, tool_calling, vision]
    context_window: 128000
  - id: text-embedding-3-small
    provider: openai
    capabilities: [embeddings]
```

`name` defaults to the id and `provider` to `"unknown"` when omitted.
`capabilities` defaults to `[chat]`. `parameters.temperature` and
`parameters.max_output_tokens` override provider defaults for that model.
`context_window` is optional. `defaults` can select a model by capability;
`default` remains the chat-default compatibility setting.

The catalog controls:

- what this endpoint returns;
- which identifiers the chat model factory accepts;
- whether a workflow run can construct a model when the worker executes.

The `provider` field selects a registered adapter. Built-in adapters are
`openai` and `openai-compatible`, both using OpenAI's protocol with separate
credentials, endpoint settings, retries, and exact HTTPS host allowlists.
Unsupported provider identifiers fail instead of silently constructing an
OpenAI client. Add an adapter to `ModelProviderRegistry` to integrate another
provider. Restart the application and workers after catalog changes.

## Model validation timing

`POST /v1/workflows/runs` does not check the catalog while accepting the
request. An unknown `model` is accepted with `202`; the failure occurs in
the worker when `LangChainChatModelFactory.create` raises
`InvalidModelError`. The run is then recorded as `failed` with an error
string. See [Workflow run endpoints](workflows.md).
