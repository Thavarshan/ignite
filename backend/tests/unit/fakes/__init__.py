"""Test doubles shared by the unit tests.

This module implements the reusable test doubles and builders.
"""

from tests.unit.fakes.asgi_stub import AsgiStub
from tests.unit.fakes.barrier_recorder import BarrierRecorder
from tests.unit.fakes.bootstrap_connection import BootstrapConnection
from tests.unit.fakes.bootstrap_container import BootstrapContainer
from tests.unit.fakes.bootstrap_engine import BootstrapEngine
from tests.unit.fakes.broken_cache import BrokenCache
from tests.unit.fakes.builders import (
    build_auth_service,
    build_channel_service,
    build_invitation_service,
    build_permission_service,
    build_reply_service,
    build_role_service,
    build_thread_service,
    build_user,
    build_user_service,
)
from tests.unit.fakes.concurrent_job import ConcurrentJob
from tests.unit.fakes.counting_model import CountingModel
from tests.unit.fakes.custom_job import CustomJob
from tests.unit.fakes.default_dependency_job import DefaultDependencyJob
from tests.unit.fakes.example_job import ExampleJob
from tests.unit.fakes.failing_eviction_cache import FailingEvictionCache
from tests.unit.fakes.failing_job import FailingJob
from tests.unit.fakes.fake_auth import FakeAuth
from tests.unit.fakes.fake_chat_model import FakeChatModel
from tests.unit.fakes.fake_chat_model_factory import FakeChatModelFactory
from tests.unit.fakes.fake_config import FakeConfig
from tests.unit.fakes.fake_connect import FakeConnect
from tests.unit.fakes.fake_context import FakeContext
from tests.unit.fakes.fake_op import FakeOp
from tests.unit.fakes.fake_redis_client import FakeRedisClient
from tests.unit.fakes.fake_request import FakeRequest
from tests.unit.fakes.fake_transaction import FakeTransaction
from tests.unit.fakes.flaky_queue import FlakyQueue
from tests.unit.fakes.guard_container import GuardContainer
from tests.unit.fakes.memory_outbox import MemoryOutbox
from tests.unit.fakes.memory_rate_limiter import MemoryRateLimiter
from tests.unit.fakes.middleware_container import MiddlewareContainer
from tests.unit.fakes.migration_connection import MigrationConnection
from tests.unit.fakes.migration_engine import MigrationEngine
from tests.unit.fakes.permanent_failure_job import PermanentFailureJob
from tests.unit.fakes.queue_container import QueueContainer
from tests.unit.fakes.queue_job import QueueJob
from tests.unit.fakes.recorder import Recorder
from tests.unit.fakes.recording_broadcaster import RecordingBroadcaster
from tests.unit.fakes.recording_dispatcher import RecordingDispatcher
from tests.unit.fakes.recording_job import RecordingJob
from tests.unit.fakes.recording_job_dispatcher import RecordingJobDispatcher
from tests.unit.fakes.recording_mailer import RecordingMailer
from tests.unit.fakes.recording_notifier import RecordingNotifier
from tests.unit.fakes.resolved_job import ResolvedJob
from tests.unit.fakes.slow_job import SlowJob
from tests.unit.fakes.stub_message_model import StubMessageModel
from tests.unit.fakes.stub_workflow_run_repository import (
    StubWorkflowRunRepository,
)
from tests.unit.fakes.unannotated_job import UnannotatedJob
from tests.unit.fakes.unavailable_cache import UnavailableCache
from tests.unit.fakes.worker_container import WorkerContainer

__all__ = [
    "AsgiStub",
    "BarrierRecorder",
    "BootstrapConnection",
    "BootstrapContainer",
    "BootstrapEngine",
    "BrokenCache",
    "ConcurrentJob",
    "CountingModel",
    "CustomJob",
    "DefaultDependencyJob",
    "ExampleJob",
    "FailingEvictionCache",
    "FailingJob",
    "FakeAuth",
    "FakeChatModel",
    "FakeChatModelFactory",
    "FakeConfig",
    "FakeConnect",
    "FakeContext",
    "FakeOp",
    "FakeRedisClient",
    "FakeRequest",
    "FakeTransaction",
    "FlakyQueue",
    "GuardContainer",
    "MemoryOutbox",
    "MemoryRateLimiter",
    "MiddlewareContainer",
    "MigrationConnection",
    "MigrationEngine",
    "PermanentFailureJob",
    "QueueContainer",
    "QueueJob",
    "Recorder",
    "RecordingBroadcaster",
    "RecordingDispatcher",
    "RecordingJob",
    "RecordingJobDispatcher",
    "RecordingMailer",
    "RecordingNotifier",
    "ResolvedJob",
    "SlowJob",
    "StubMessageModel",
    "StubWorkflowRunRepository",
    "UnannotatedJob",
    "UnavailableCache",
    "WorkerContainer",
    "build_auth_service",
    "build_channel_service",
    "build_invitation_service",
    "build_permission_service",
    "build_reply_service",
    "build_role_service",
    "build_thread_service",
    "build_user",
    "build_user_service",
]
