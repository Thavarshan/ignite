"""Console route definitions.

This module implements the console command registry.
"""

from ignite.routes.console.commands import (
    about,
    ai_prune,
    key_generate,
    migrate,
    migrate_refresh,
    migrate_rollback,
    outbox_relay,
    queue_clear,
    queue_status,
    rbac_seed,
    seed,
    seed_demo,
    throttle_clear,
)

COMMANDS = {
    "about": about,
    "key:generate": key_generate,
    "migrate": migrate,
    "migrate:refresh": migrate_refresh,
    "migrate:rollback": migrate_rollback,
    "db:seed": seed,
    "db:seed-demo": seed_demo,
    "rbac:seed": rbac_seed,
    "queue:status": queue_status,
    "queue:clear": queue_clear,
    "throttle:clear": throttle_clear,
    "outbox:relay": outbox_relay,
    "ai:prune": ai_prune,
}
