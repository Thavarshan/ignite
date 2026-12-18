"""Console route definitions.

This module implements the console command registry.
"""

from ignite.routes.console.commands import (
    about,
    key_generate,
    migrate,
    migrate_rollback,
    queue_clear,
    queue_status,
    rbac_seed,
    seed,
    throttle_clear,
)

COMMANDS = {
    "about": about,
    "key:generate": key_generate,
    "migrate": migrate,
    "migrate:rollback": migrate_rollback,
    "db:seed": seed,
    "rbac:seed": rbac_seed,
    "queue:status": queue_status,
    "queue:clear": queue_clear,
    "throttle:clear": throttle_clear,
}
