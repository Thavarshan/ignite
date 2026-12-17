"""Tests for queued job definitions and resolution."""

import pytest

from ignite.app.exceptions import InvalidJobError
from ignite.app.foundation.loader import load_config
from ignite.app.jobs import (
    Job,
    SendAccountDeletedEmailJob,
    SendAccountUpdatedEmailJob,
    SendWelcomeEmailJob,
)
from ignite.app.jobs.registry import resolve_job
from tests.unit.fakes import RecordingMailer
from tests.unit.fakes.custom_job import CustomJob
from tests.unit.fakes.example_job import ExampleJob


def test_job_metadata_defaults() -> None:
    """Expose the default queue metadata."""
    assert ExampleJob.queue == "default"
    assert ExampleJob.tries == 1
    assert ExampleJob.backoff == (0.0,)
    assert ExampleJob.timeout is None


def test_job_metadata_can_be_overridden() -> None:
    """Allow jobs to customise their queue metadata."""
    assert CustomJob.queue == "custom"
    assert CustomJob.tries == 3
    assert CustomJob.backoff == (1.0, 2.0)
    assert CustomJob.timeout == 5.0


def test_job_serialises_its_payload() -> None:
    """Round-trip a job through its serialised payload."""
    job = ExampleJob(value="hello")

    payload = job.payload()

    assert payload == {"value": "hello"}
    assert ExampleJob.from_payload(payload) == job
    assert ExampleJob.path().endswith(":ExampleJob")


async def test_welcome_email_job_sends_mail() -> None:
    """Deliver the welcome message."""
    mailer = RecordingMailer()

    await SendWelcomeEmailJob(
        name="Ada",
        email="ada@example.com",
    ).handle(mailer)

    assert len(mailer.messages) == 1
    assert mailer.messages[0].to == "ada@example.com"


async def test_account_updated_job_sends_mail() -> None:
    """Deliver the account-update message."""
    mailer = RecordingMailer()

    await SendAccountUpdatedEmailJob(
        name="Ada",
        email="ada@example.com",
    ).handle(mailer)

    assert mailer.messages[0].subject == "Your Ignite account was updated"


async def test_account_deleted_job_sends_mail() -> None:
    """Deliver the account-deletion message."""
    mailer = RecordingMailer()

    await SendAccountDeletedEmailJob(
        name="Ada",
        email="ada@example.com",
    ).handle(mailer)

    assert mailer.messages[0].subject == "Your Ignite account was deleted"


def test_resolve_job_returns_the_class() -> None:
    """Resolve a job from its stored path."""
    assert resolve_job(ExampleJob.path()) is ExampleJob


@pytest.mark.parametrize(
    "path",
    [
        "",
        "tests.unit.test_jobs",
        "tests.unit.test_jobs:Missing",
        "tests.unit.test_jobs:len",
        "tests.unit.fakes:RecordingMailer",
    ],
)
def test_resolve_job_rejects_invalid_paths(path: str) -> None:
    """Raise a domain error for malformed or non-job paths."""
    with pytest.raises(InvalidJobError):
        resolve_job(path)


def test_invalid_job_error_message() -> None:
    """Name the job that could not be resolved."""
    error = InvalidJobError("tests.unit.test_jobs:Missing")

    assert "tests.unit.test_jobs:Missing" in str(error)
    assert error.code == "invalid_job"


def test_retry_after_outlasts_every_job_timeout() -> None:
    """Keep a running job from being re-reserved before it times out."""
    retry_after = load_config().get_float("queue.retry_after")
    timeouts = [
        job.timeout for job in _job_classes() if job.timeout is not None
    ]

    assert timeouts
    assert retry_after > max(timeouts)


def _job_classes() -> list[type[Job]]:
    """Return every job class, including classes defined below subclasses."""
    found: list[type[Job]] = []
    pending: list[type[Job]] = list(Job.__subclasses__())
    while pending:
        job = pending.pop()
        found.append(job)
        pending.extend(job.__subclasses__())
    return found
