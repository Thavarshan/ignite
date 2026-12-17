# Support utilities

`ignite.app.support` contains small, dependency-free helpers used by the
application: attempts, garbage collection, key management, lookups, password
hashing, path matching, slugs and integrity error translation.

## Attempt

`attempt` turns expected failures into data:

```python
from ignite.app.support.attempt import attempt
from ignite.app.support.err import Err
from ignite.app.support.ok import Ok

match await attempt(fetch_user(user_id), catch=TimeoutError):
    case Ok(user):
        print(user.name)
    case Err(error):
        logger.warning("lookup timed out", exc_info=error)
```

| Type | Meaning |
| --- | --- |
| `Ok(value)` | Success, even when `value` is `None` |
| `Err(error)` | A caught exception |
| `Result[T, E]` | `Ok[T] \| Err[E]` |

Only the types in `catch` are converted. Other exceptions and task
cancellation propagate. Use a normal `try`/`except` when handling is
local and one-off.

## Garbage collection

```python
from ignite.app.support.garbage import (
    collect_garbage,
    collect_garbage_async,
    configure_garbage,
    freeze_garbage,
    tune_garbage,
)
```

| Helper | Effect |
| --- | --- |
| `configure_garbage(config)` | Apply `gc.yaml` thresholds and optional freeze |
| `tune_garbage((700, 10, 10))` | Set generational thresholds |
| `freeze_garbage()` | Exclude currently tracked objects from future scans |
| `collect_garbage(generation=2)` | Run a collection, return collected count |
| `collect_garbage_async(generation=2)` | Run it in a thread |

The application builder applies `gc.yaml` when it creates the app, and
the lifespan collects on shutdown. The queue worker collects every
`queue.gc_every_jobs` jobs.

## Password hashing

```python
from ignite.app.support.hashing import (
    BcryptHasher,
    hash_password,
    verify_password,
)

hashed = hash_password("secret")
assert verify_password("secret", hashed)

hasher = BcryptHasher()
assert hasher.verify("secret", hasher.hash("secret"))
```

`BcryptHasher` implements the `Hasher` contract and is the default
binding. bcrypt has a 72-byte input limit and produces a salted hash.

## Application keys

```python
from ignite.app.support.key import generate_key, write_app_key

key = generate_key()  # "base64:<32 random bytes>"
write_app_key(env_path, key, example=example_path)
```

`write_app_key` replaces the first `APP_KEY=` line, appends one when
missing, and seeds a missing file from the example file when available.
It never prints or logs the key.

## Slugs

```python
from ignite.app.support.slug import slugify, unique_slug

slugify("Café & Tea!", fallback="channel")  # "cafe-tea"


async def taken(candidate: str) -> bool:
    return candidate in {"hello", "hello-2"}


await unique_slug("Hello!", taken, fallback="thread")  # "hello-3"
```

`unique_slug` appends numeric suffixes until the async `exists`
predicate reports a free candidate. Pass `current` when updating a record
so an unchanged slug is not treated as a conflict with itself.

## Lookups

```python
from ignite.app.support.lookup import require_found

record = require_found(
    await repository.find(identifier),
    lambda: WorkflowRunNotFoundError(str(identifier)),
)
```

`require_found` returns the value or raises the error produced by the
factory. It keeps "load or fail" logic out of controllers.

## Path matching

```python
from ignite.app.support.path import matches_path

matches_path("/docs/assets", ["/docs"])  # True
matches_path("/documentation", ["/docs"])  # False
```

A path matches when it equals a prefix or starts with
`prefix.rstrip("/") + "/"`.

## Integrity error translation

```python
from ignite.app.support.transactions import translating_integrity_errors

async with translating_integrity_errors(
    lambda: EmailAlreadyRegisteredError(email),
):
    await repository.save(user)
```

The context manager catches SQLAlchemy `IntegrityError` and raises the
domain error (`from` the original). Other exceptions pass through.
