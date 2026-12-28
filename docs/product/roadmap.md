# Roadmap

Ignite is evolving from a community discussion platform into an
AI-powered customer support platform. This roadmap records the intended
order of work. Items are **planned** until a release note says otherwise;
nothing here is a delivery date.

## How to read this page

- **Now** — implemented in the current codebase.
- **Next** — the active focus; design work may be unfinished and APIs may
  change.
- **Later** — committed direction, not yet designed in detail.

## Now: foundations

Implemented today:

- Versioned JSON API (`/v1`) with JWT authentication, token revocation,
  throttling, and a consistent error envelope.
- Role-based access control: seeded `admin`, `agent`, and `user` roles,
  `<resource>:<action>` permissions, and policy checks.
- Conversations as channels, threads, and replies, including a reserved
  `support` channel that assigns new threads to the least-loaded agent
  and restricts visibility to the author, the assigned agent, and
  administrators.
- A durable, database-backed queue (atomic reservation, retries with
  backoff, timeouts, `failed_jobs`) and domain events with mail,
  notification, and logging listeners.
- AI workflow runs: queue a prompt, execute it on a worker through a
  LangGraph graph and a LangChain chat model, persist the run, and cache
  completions per user, model, and temperature.
- Application-level knowledge-base management: update the singleton base,
  register and manage sources, and retain versioned text snapshots with
  checksums. URL sources can be marked for refresh, but they are not fetched
  or ingested yet; see the [knowledge API](../api/knowledge.md).
- A Vite + React single-page web application covering sign-in, channels,
  threads, AI
  workflow runs, and administration of users, roles, and permissions.
- Quality gates: strict typing, linting, architecture contracts, and a
  95% branch-coverage requirement in CI.

## Next: ticket operations and routing

In progress:

- The first-class single-tenant ticket model, lifecycle, conversation, and
  private staff notes, kept distinct from the existing forum.
- Customer and agent ticket API operations: create and follow tickets,
  work the unassigned or assigned queue, and record status history.
- Customer, agent, and administrator web experiences over the ticket API.
- Team assignment and routing rules, generalising today's least-loaded
  agent assignment in the legacy `support` forum channel.
- SLA tracking and operational visibility over the ticket queue.

## Later: AI assistance and agents

Planned:

- AI ticket classification and prioritisation at intake, recorded on the
  ticket with the model and run that produced it.
- AI-generated response drafts and resolution assistance, shown to an
  agent for approval or editing before anything is sent.
- Knowledge ingestion and retrieval-augmented generation (RAG), building
  on the implemented source-management API. URL fetching, chunking,
  embeddings, and retrieval are not yet implemented.
- AI agents with controlled tool execution: named tools, least-privilege
  credentials, and a reviewable record of every call.
- Human-in-the-loop approval and escalation points inside workflows.
- Persistent, checkpointed multi-step workflow execution, so long
  conversations can pause, resume, and be resumed by a person.
- Audit trails and usage tracking for AI runs, jobs, and approvals.
- Integrations with external customer communication systems (email
  today via Resend; further channels deliberately later).

The AI layer will remain model-provider agnostic: new providers enter
through the model catalog and factory contracts, not by rewriting
workflows.

## Non-goals for this roadmap

- Replacing the existing architecture, authentication, or data model
  wholesale. The ticket and AI work extends the current foundations.
- Advertising planned capabilities as shipped. Documentation and release
  notes distinguish implemented from planned behaviour.

## Suggesting changes

Open a feature request with the problem it solves, a proposed solution,
alternatives considered, and the expected impact. Roadmap order changes
with maintainer capacity; the issue tracker, not this page, is the
working record.
