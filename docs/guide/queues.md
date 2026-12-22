# Queues and jobs

Ignite's queue is durable: a job is a validated payload stored in the
`jobs` table, not an in-memory object. Workers can run in a separate
process, survive restarts, and reserve work atomically with
`SELECT … FOR UPDATE SKIP LOCKED`.

## Architecture

```text
request / listener
  └─ JobDispatcher.dispatch(job, delay=...)
      └─ JobRepository.push()
          └─ INSERT INTO jobs (payload, queue, attempts, ...)


worker process
  └─ QueueWorker.work(queue=..., concurrency=...)
      └─ DatabaseQueue.reserve()
          └─ JobSnapshot
              └─ resolve_job(name) → Job.from_payload()
                  └─ JobResolver(container).dependencies(job)
                      └─ job.handle(**dependencies)
                          ├─ success → DELETE job
                          ├─ transient → release with backoff
                          └─ exhausted → failed_jobs + DELETE
```

## Defining a job

```python
from ignite.app.contracts.mailer import Mailer
from ignite.app.enums.queue import Queue
from ignite.app.jobs.job import Job


class SendDigestJob(Job):
    queue = Queue.MAIL
    tries = 3
    backoff = (5.0, 30.0, 120.0)
    timeout = 60.0

    user_id: int
    period: str

    async def handle(self, mailer: Mailer) -> None:
        await mailer.send(build_digest(self.user_id, self.period))
```

`Job` extends Pydantic's `BaseModel` and `ABC`:

| Member | Meaning |
| --- | --- |
| `queue` | Queue name, default `"default"` |
| `tries` | Maximum attempts, default `1` |
| `backoff` | Delay sequence in seconds, default `(0.0,)` |
| `timeout` | Per-attempt timeout in seconds, or `None` |
| `handle(...)` | Async method that performs the work; subclasses declare their services as typed parameters |
| `path()` | Stable import path, `module:qualname` |
| `payload()` | JSON-serializable field data |
| `from_payload(data)` | Validate stored data back into a job |

Fields declared as Pydantic attributes are the job's durable payload.
`extra="forbid"` means an unknown field in stored data fails validation
instead of being silently dropped.

Handlers may declare service dependencies in their signature. The worker
resolves every parameter without a default from the request container
using its type annotation:

```python
async def handle(self, mailer: Mailer, cache: Cache) -> None: ...
```

A missing type annotation raises `InvalidJobError`. Dependencies are
resolved from a fresh request scope per job, so a handler sees the same
services as a controller.

## Dispatching

Depend on the `JobDispatcher` contract:

```python
from ignite.app.contracts.job_dispatcher import JobDispatcher


class SendDigestAction:
    def __init__(self, jobs: JobDispatcher) -> None:
        self.jobs = jobs

    async def execute(self, user_id: int) -> None:
        job_id = await self.jobs.dispatch(
            SendDigestJob(user_id=user_id, period="weekly"),
            delay=30.0,
        )
```

`dispatch` returns the job's UUID. The insert uses the current
request-scoped session: when a transaction is already active it joins that
transaction through a `SAVEPOINT` and is committed with the request;
otherwise the write opens and commits its own transaction. `delay` sets
`available_at = now + delay`.

## Worker

Start a worker with the console command:

```bash
uv run ignite queue:work
uv run ignite queue:work --queue mail --concurrency 8
uv run ignite queue:work --once
```

During local development, `make serve` starts a worker for the configured
default queues (`default` and `mail`) and a separate AI worker. The AI worker
defaults to concurrency `2`; override it with
`make serve AI_QUEUE_CONCURRENCY=4`. The separate process keeps long AI runs
from delaying email delivery.

Options:

| Option | Meaning |
| --- | --- |
| `--queue <name>` | Process one queue; omit to process `queue.default_queues` (`default` and `mail`, not `ai`) |
| `--concurrency <n>` | Number of worker tasks in this process |
| `--once` | Process one job per task, then exit |

`QueueWorker.work()` creates `concurrency` tasks, each of which reserves,
executes, and repeats. When `once` is true, each task stops after one
job, so a `--once` run with concurrency 4 can process up to four jobs.

Configuration in `queue.yaml`:

```yaml
concurrency: 4
poll_interval: 0.5
retry_after: 300
gc_every_jobs: 100
```

| Setting | Meaning |
| --- | --- |
| `concurrency` | Default number of worker tasks |
| `poll_interval` | Sleep between empty reservations |
| `retry_after` | Seconds before a reservation is considered stale |
| `gc_every_jobs` | Run a garbage collection every N processed jobs |

The worker performs a full collection off the event loop every
`gc_every_jobs` jobs to keep long-running processes from accumulating
cyclic garbage.

## Reservation and retries

`DatabaseQueue.reserve()` selects the oldest available job:

```text
available_at <= now
AND (reserved_at IS NULL OR reserved_at <= now - retry_after)
```

It locks the row with `SKIP LOCKED`, sets `reserved_at`, `reserved_by`,
and increments `attempts`.

On success the job row is deleted. On failure:

- if `attempts < max_attempts`, the job is released with
  `available_at = now + backoff[min(attempts - 1, len(backoff) - 1)]`;
- otherwise it is written to `failed_jobs` and removed from `jobs`.

`RunWorkflowJob`, for example, has `tries = 2` and `backoff = (10, 60)`.
The first failure waits 10 seconds; the second exhausts the attempts.

## Built-in jobs

| Job | Queue | Tries | Backoff | Timeout |
| --- | --- | --- | --- | --- |
| `SendWelcomeEmailJob` | `mail` | 3 | 5, 30, 120 | none |
| `SendAccountUpdatedEmailJob` | `mail` | 3 | 5, 30, 120 | none |
| `SendAccountDeletedEmailJob` | `mail` | 3 | 5, 30, 120 | none |
| `RunWorkflowJob` | `ai` | 2 | 10, 60 | 120 s |

The default worker never processes the `ai` queue, so long model calls cannot
delay mail. Run AI work in its own process:

```bash
uv run ignite queue:work --queue mail --concurrency 4
uv run ignite queue:work --queue ai --concurrency 2
```

## Inspecting, retrying and clearing

```bash
uv run ignite queue:status
uv run ignite queue:retry                 # requeue every failed job
uv run ignite queue:retry --queue mail    # requeue one queue's failed jobs
uv run ignite queue:retry --id <uuid>     # requeue one failed job
uv run ignite queue:forget <uuid>         # delete one failed job for good
uv run ignite queue:clear
```

`queue:status` prints pending and failed counts. `queue:clear` deletes
**waiting** jobs and returns the removed count; it does not clear
`failed_jobs`.

## Failure records

`failed_jobs` keeps the job's identifier, queue, name, payload, exception
class, message, attempts, `max_attempts`, `timeout`, `backoff`, and
timestamps. `queue:retry` moves a failed job back to `jobs` under the same
identifier, with its attempts reset. `queue:forget` deletes it permanently.

## Operational notes

- Queue names are declared on job classes. Nothing validates them at
  startup.
- The resolver imports the stored path with `importlib` and checks that the
  result is a `Job` subclass. Treat write access to the `jobs` table as
  trusted.
- A job that runs longer than `queue.retry_after` can be reserved again by
  another worker. The default of 300 seconds is above every built-in job
  timeout. The queue refuses to start with an `InvalidConfigError` when
  `queue.retry_after` is not longer than the longest timeout any job class
  declares, so the invariant also holds for your own jobs.
- Permanent errors (an unknown job, an unavailable model, an invalid payload,
  or a dependency the container cannot provide) are recorded in `failed_jobs`
  at once instead of being retried.
- A database error while reserving or completing a job is logged and the
  worker slot keeps running. It does not stop the other slots.

See [Known limitations](../reference/limitations.md) for the current
retry/timing caveats.
