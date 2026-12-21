"""Console entry point for the ``ignite`` command.

This module implements the console entry point for the ``ignite`` command.
"""

import argparse
from uuid import UUID

import uvicorn

from ignite.routes.console import (
    COMMANDS,
    forget_failed_job,
    queue_work,
    retry_failed_jobs,
    seed_load,
)


def serve(host: str, port: int, *, reload: bool, workers: int | None) -> None:
    """Run the HTTP server with uvicorn.

    Args:
        host: Host to bind.
        port: Port to bind.
        reload: Whether to reload on file changes.
        workers: Worker processes; uvicorn's WEB_CONCURRENCY when omitted.
    """
    uvicorn.run(
        "ignite.bootstrap.app:create_app",
        factory=True,
        host=host,
        port=port,
        reload=reload,
        workers=workers,
    )


def main() -> None:
    """Run the ``ignite`` console application.

    The ``ignite`` console application is run.
    """
    parser = argparse.ArgumentParser(prog="ignite")
    subcommands = parser.add_subparsers(dest="command")

    serve_parser = subcommands.add_parser("serve", help="Run the HTTP server.")
    serve_parser.add_argument("--host", default="127.0.0.1")
    serve_parser.add_argument("--port", default=8000, type=int)
    serve_parser.add_argument("--reload", action="store_true")
    serve_parser.add_argument("--workers", default=None, type=int)

    work_parser = subcommands.add_parser(
        "queue:work",
        help="Process queued jobs.",
    )
    work_parser.add_argument("--queue", default=None)
    work_parser.add_argument("--concurrency", default=None, type=int)
    work_parser.add_argument("--once", action="store_true")

    retry_parser = subcommands.add_parser(
        "queue:retry",
        help="Requeue failed jobs.",
    )
    retry_parser.add_argument("--id", default=None, type=UUID)
    retry_parser.add_argument("--queue", default=None)

    forget_parser = subcommands.add_parser(
        "queue:forget",
        help="Delete a failed job.",
    )
    forget_parser.add_argument("id", type=UUID)

    load_parser = subcommands.add_parser(
        "db:seed-load",
        help="Seed local load-test data.",
    )
    load_parser.add_argument("--users", default=500, type=int)
    load_parser.add_argument("--channels", default=25, type=int)
    load_parser.add_argument("--threads", default=10_000, type=int)
    load_parser.add_argument("--replies", default=30_000, type=int)
    load_parser.add_argument("--seed", default=1234, type=int)
    load_parser.add_argument("--purge", action="store_true")

    for name in COMMANDS:
        subcommands.add_parser(name)

    args = parser.parse_args()
    if args.command == "serve":
        serve(args.host, args.port, reload=args.reload, workers=args.workers)
    elif args.command == "queue:work":
        queue_work(
            queue=args.queue,
            concurrency=args.concurrency,
            once=args.once,
        )
    elif args.command == "queue:retry":
        retry_failed_jobs(job_id=args.id, queue=args.queue)
    elif args.command == "queue:forget":
        forget_failed_job(job_id=args.id)
    elif args.command == "db:seed-load":
        seed_load(
            users=args.users,
            channels=args.channels,
            threads=args.threads,
            replies=args.replies,
            seed=args.seed,
            purge=args.purge,
        )
    elif args.command in COMMANDS:
        COMMANDS[args.command]()
    else:
        parser.print_help()


if __name__ == "__main__":  # pragma: no cover
    main()
