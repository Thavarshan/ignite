# Product overview

Ignite is an AI-powered customer support platform where customers raise
tickets, agents work them with AI assistance, and administrators control
routing, permissions, and automation. The current product is single-tenant;
workspace and tenant scoping are not part of the ticket domain.

🎫 Building an AI-powered customer support platform for conversations,
ticket workflows, and human-in-the-loop assistance.

This page is the product contract for the documentation site. It states
what Ignite is for, what it does today, and what is planned — so readers
never have to guess whether a described capability exists.

## Who Ignite is for

- **Customers** who need help and want a clear place to ask, follow up,
  and see progress.
- **Support agents** who work a queue of tickets and conversations, and
  who should spend their time on judgement calls, not searching and
  drafting from scratch.
- **Administrators** who manage teams, permissions, routing
  rules, and the boundaries of what automation may do.

Ignite is maintained as an independently developed open-source project. It
is not affiliated with any other support product that inspired the
direction taken here.

## What exists today

The current codebase is the foundation the product is being built on:

| Capability | Status | Where |
| --- | --- | --- |
| Accounts, JWT auth, token revocation | Implemented | [Authentication](../guide/authentication.md) |
| RBAC roles (`admin`, `agent`, `user`) and permissions | Implemented | [Authorization](../guide/authorization.md) |
| Channels, threads, replies (conversations) | Implemented | [API reference](../api/forum.md) |
| Reserved `support` forum channel with least-loaded agent assignment | Implemented (compatibility) | [Forum endpoints](../api/forum.md) |
| Private support tickets with lifecycle, queue, and internal notes | Implemented | [Ticket endpoints](../api/tickets.md) |
| Durable queue with retries and failed-job records | Implemented | [Queues and jobs](../guide/queues.md) |
| AI workflow runs (queued, persisted, cached) | Implemented | [AI workflows](../guide/ai-workflows.md) |
| Knowledge-base metadata, source management, and versioned text snapshots | Implemented | [Knowledge endpoints](../api/knowledge.md) |
| URL ingestion, chunking, embeddings, retrieval/RAG | Planned | [Roadmap](roadmap.md) |
| Web app: sign-in, channels, threads, workflows, admin | Implemented | [Frontend](../guide/frontend.md) |

Support tickets are now separate from the public forum. The reserved
`support` channel remains available for existing clients, but new support
work uses tickets with explicit status, priority, assignment, private notes,
and ownership checks. SLA automation and ticket-facing UI remain planned.

## Product principles

**Human-in-the-loop.** AI classification, drafted responses, and tool
calls are proposals. A person approves, edits, or escalates before
anything customer-visible happens. Escalation is a designed path, not
an error state.

**Provider-agnostic AI.** Models are reached through a catalog and
contracts (`ChatModelFactory`, `models.yaml`), not hard-coded to one
vendor. A specific model may be the current default; it is not a
permanent dependency or part of the product identity.

**Durable, auditable execution.** AI work runs on the queue as persisted
workflow runs and jobs, so a run can be inspected, retried, or failed
visibly instead of disappearing inside a web request.

**Teams before automation.** Assignment, routing, and permissions come
first; automation earns wider powers only behind those controls.

**Honest documentation.** Planned features are labelled planned. If a
page describes behaviour, it describes behaviour that exists or is
explicitly marked as in development.

## Planned product shape

The full sequence is on the [roadmap](roadmap.md). In brief:

1. **Ticket operations** — SLA tracking, routing configuration, and
   customer/agent/admin experiences over the first-class ticket domain.
2. **AI assistance** — classification and prioritisation on intake,
  drafted replies and resolution suggestions for agent approval, and
  retrieval-augmented generation over approved knowledge sources. Source
  management and versioned text snapshots exist; ingestion and retrieval
  remain planned.
3. **Agents and operations** — AI agents with controlled tool execution,
   human approval and escalation points, persistent checkpointed
   workflows, audit trails, usage tracking, and integrations with
   external communication systems.

## Status

Ignite is alpha software. APIs and internal contracts may change between
releases. See [Known limitations](../reference/limitations.md) for
behaviour that is implemented but intentionally not yet hardened.
