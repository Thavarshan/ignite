"""Application exceptions.

This module implements the application exceptions.
"""

from ignite.app.exceptions.ai_content_error import AIContentError
from ignite.app.exceptions.ai_execution_error import AIExecutionError
from ignite.app.exceptions.application_error import ApplicationError
from ignite.app.exceptions.authentication_error import AuthenticationError
from ignite.app.exceptions.built_in_role_error import BuiltInRoleError
from ignite.app.exceptions.channel_not_found_error import (
    ChannelNotFoundError,
)
from ignite.app.exceptions.channel_slug_already_taken_error import (
    ChannelSlugAlreadyTakenError,
)
from ignite.app.exceptions.disk_url_unavailable_error import (
    DiskUrlUnavailableError,
)
from ignite.app.exceptions.email_already_registered_error import (
    EmailAlreadyRegisteredError,
)
from ignite.app.exceptions.forbidden_error import ForbiddenError
from ignite.app.exceptions.invalid_config_error import InvalidConfigError
from ignite.app.exceptions.invalid_credentials_error import (
    InvalidCredentialsError,
)
from ignite.app.exceptions.invalid_job_error import InvalidJobError
from ignite.app.exceptions.invalid_knowledge_source_error import (
    InvalidKnowledgeSourceError,
)
from ignite.app.exceptions.invalid_model_error import InvalidModelError
from ignite.app.exceptions.invalid_model_provider_error import (
    InvalidModelProviderError,
)
from ignite.app.exceptions.invalid_password_reset_token_error import (
    InvalidPasswordResetTokenError,
)
from ignite.app.exceptions.invalid_path_error import InvalidPathError
from ignite.app.exceptions.invalid_permission_name_error import (
    InvalidPermissionNameError,
)
from ignite.app.exceptions.invalid_setup_token_error import (
    InvalidSetupTokenError,
)
from ignite.app.exceptions.invalid_ticket_assignee_error import (
    InvalidTicketAssigneeError,
)
from ignite.app.exceptions.invalid_ticket_transition_error import (
    InvalidTicketTransitionError,
)
from ignite.app.exceptions.invalid_token_error import InvalidTokenError
from ignite.app.exceptions.invalid_workflow_run_transition_error import (
    InvalidWorkflowRunTransitionError,
)
from ignite.app.exceptions.invitation_not_pending_error import (
    InvitationNotPendingError,
)
from ignite.app.exceptions.knowledge_source_not_found_error import (
    KnowledgeBaseNotFoundError,
    KnowledgeSourceNotFoundError,
)
from ignite.app.exceptions.last_administrator_error import (
    LastAdministratorError,
)
from ignite.app.exceptions.missing_config_error import MissingConfigError
from ignite.app.exceptions.permission_name_already_taken_error import (
    PermissionNameAlreadyTakenError,
)
from ignite.app.exceptions.permission_not_found_error import (
    PermissionNotFoundError,
)
from ignite.app.exceptions.quota_exceeded_error import QuotaExceededError
from ignite.app.exceptions.registration_closed_error import (
    RegistrationClosedError,
)
from ignite.app.exceptions.reply_not_found_error import ReplyNotFoundError
from ignite.app.exceptions.reserved_channel_error import ReservedChannelError
from ignite.app.exceptions.role_not_found_error import RoleNotFoundError
from ignite.app.exceptions.role_slug_already_taken_error import (
    RoleSlugAlreadyTakenError,
)
from ignite.app.exceptions.thread_not_found_error import ThreadNotFoundError
from ignite.app.exceptions.thread_slug_already_taken_error import (
    ThreadSlugAlreadyTakenError,
)
from ignite.app.exceptions.ticket_not_found_error import TicketNotFoundError
from ignite.app.exceptions.too_many_requests_error import (
    TooManyRequestsError,
)
from ignite.app.exceptions.unsupported_model_capability_error import (
    UnsupportedModelCapabilityError,
)
from ignite.app.exceptions.user_not_found_error import UserNotFoundError
from ignite.app.exceptions.workflow_run_not_found_error import (
    WorkflowRunNotFoundError,
)

__all__ = [
    "AIContentError",
    "AIExecutionError",
    "ApplicationError",
    "AuthenticationError",
    "BuiltInRoleError",
    "ChannelNotFoundError",
    "ChannelSlugAlreadyTakenError",
    "DiskUrlUnavailableError",
    "EmailAlreadyRegisteredError",
    "ForbiddenError",
    "InvalidConfigError",
    "InvalidCredentialsError",
    "InvalidJobError",
    "InvalidKnowledgeSourceError",
    "InvalidModelError",
    "InvalidModelProviderError",
    "InvalidPasswordResetTokenError",
    "InvalidPathError",
    "InvalidPermissionNameError",
    "InvalidSetupTokenError",
    "InvalidTicketAssigneeError",
    "InvalidTicketTransitionError",
    "InvalidTokenError",
    "InvalidWorkflowRunTransitionError",
    "InvitationNotPendingError",
    "KnowledgeBaseNotFoundError",
    "KnowledgeSourceNotFoundError",
    "LastAdministratorError",
    "MissingConfigError",
    "PermissionNameAlreadyTakenError",
    "PermissionNotFoundError",
    "QuotaExceededError",
    "RegistrationClosedError",
    "ReplyNotFoundError",
    "ReservedChannelError",
    "RoleNotFoundError",
    "RoleSlugAlreadyTakenError",
    "ThreadNotFoundError",
    "ThreadSlugAlreadyTakenError",
    "TicketNotFoundError",
    "TooManyRequestsError",
    "UnsupportedModelCapabilityError",
    "UserNotFoundError",
    "WorkflowRunNotFoundError",
]
