"""Application service provider.

This module implements the application service provider.
"""

from dishka import Provider, Scope

from ignite.app.actions.add_ticket_message import AddTicketMessageAction
from ignite.app.actions.complete_password_reset import (
    CompletePasswordResetAction,
)
from ignite.app.actions.complete_password_setup import (
    CompletePasswordSetupAction,
)
from ignite.app.actions.create_channel import CreateChannelAction
from ignite.app.actions.create_knowledge_source import (
    CreateKnowledgeSourceAction,
)
from ignite.app.actions.create_permission import CreatePermissionAction
from ignite.app.actions.create_reply import CreateReplyAction
from ignite.app.actions.create_role import CreateRoleAction
from ignite.app.actions.create_thread import CreateThreadAction
from ignite.app.actions.create_ticket import CreateTicketAction
from ignite.app.actions.delete_channel import DeleteChannelAction
from ignite.app.actions.delete_knowledge_source import (
    DeleteKnowledgeSourceAction,
)
from ignite.app.actions.delete_permission import DeletePermissionAction
from ignite.app.actions.delete_reply import DeleteReplyAction
from ignite.app.actions.delete_role import DeleteRoleAction
from ignite.app.actions.delete_thread import DeleteThreadAction
from ignite.app.actions.delete_user import DeleteUserAction
from ignite.app.actions.detach_role_permission import (
    DetachRolePermissionAction,
)
from ignite.app.actions.detach_user_role import DetachUserRoleAction
from ignite.app.actions.invite_user import InviteUserAction
from ignite.app.actions.login import LoginUserAction
from ignite.app.actions.logout_user import LogoutUserAction
from ignite.app.actions.refresh_knowledge_source import (
    RefreshKnowledgeSourceAction,
)
from ignite.app.actions.register_user import RegisterUserAction
from ignite.app.actions.request_password_reset import RequestPasswordResetAction
from ignite.app.actions.resend_invitation import ResendInvitationAction
from ignite.app.actions.run_workflow import RunWorkflowAction
from ignite.app.actions.set_knowledge_source_enabled import (
    SetKnowledgeSourceEnabledAction,
)
from ignite.app.actions.sync_role_permissions import (
    SyncRolePermissionsAction,
)
from ignite.app.actions.sync_user_roles import SyncUserRolesAction
from ignite.app.actions.update_channel import UpdateChannelAction
from ignite.app.actions.update_knowledge_base import UpdateKnowledgeBaseAction
from ignite.app.actions.update_knowledge_source import (
    UpdateKnowledgeSourceAction,
)
from ignite.app.actions.update_permission import UpdatePermissionAction
from ignite.app.actions.update_reply import UpdateReplyAction
from ignite.app.actions.update_role import UpdateRoleAction
from ignite.app.actions.update_thread import UpdateThreadAction
from ignite.app.actions.update_ticket import UpdateTicketAction
from ignite.app.actions.update_user import UpdateUserAction
from ignite.app.ai.models.model_catalog import ModelCatalog
from ignite.app.contracts.activity_manager import ActivityManager
from ignite.app.contracts.cache import Cache
from ignite.app.contracts.channel_manager import ChannelManager
from ignite.app.contracts.channel_repository import ChannelRepository
from ignite.app.contracts.event_dispatcher import (
    EventDispatcher,
)
from ignite.app.contracts.hasher import Hasher
from ignite.app.contracts.invitation_manager import InvitationManager
from ignite.app.contracts.knowledge_manager import KnowledgeManager
from ignite.app.contracts.knowledge_repository import KnowledgeRepository
from ignite.app.contracts.permission_manager import PermissionManager
from ignite.app.contracts.permission_repository import PermissionRepository
from ignite.app.contracts.reply_manager import ReplyManager
from ignite.app.contracts.reply_repository import ReplyRepository
from ignite.app.contracts.role_manager import RoleManager
from ignite.app.contracts.role_repository import RoleRepository
from ignite.app.contracts.thread_manager import ThreadManager
from ignite.app.contracts.thread_repository import ThreadRepository
from ignite.app.contracts.ticket_manager import TicketManager
from ignite.app.contracts.ticket_repository import TicketRepository
from ignite.app.contracts.user_manager import UserManager
from ignite.app.contracts.user_repository import UserRepository
from ignite.app.repositories.channel import SqlChannelRepository
from ignite.app.repositories.knowledge import SqlKnowledgeRepository
from ignite.app.repositories.permission import SqlPermissionRepository
from ignite.app.repositories.reply import SqlReplyRepository
from ignite.app.repositories.role import SqlRoleRepository
from ignite.app.repositories.thread import SqlThreadRepository
from ignite.app.repositories.ticket import SqlTicketRepository
from ignite.app.repositories.user import SqlUserRepository
from ignite.app.repositories.user_activity import SqlUserActivityRepository
from ignite.app.services.channel import ChannelService
from ignite.app.services.invitation import InvitationService
from ignite.app.services.knowledge import KnowledgeService
from ignite.app.services.permission import PermissionService
from ignite.app.services.reply import ReplyService
from ignite.app.services.role import RoleService
from ignite.app.services.thread import ThreadService
from ignite.app.services.ticket import TicketService
from ignite.app.services.user import UserService
from ignite.app.support.hashing import BcryptHasher
from ignite.app.support.repository import Config


class AppServiceProvider(Provider):
    """Binds configuration, repositories, services and actions.

    The configuration, repositories, services and actions is bound.
    """

    def __init__(self) -> None:
        """Bind the services this provider supplies.

        Each binding is registered with the container at its scope.
        """
        super().__init__()
        for app_source in (
            self.hasher,
            ModelCatalog,
        ):
            self.provide(app_source, scope=Scope.APP)
        for request_source in (
            SqlUserRepository,
            self.user_repository,
            SqlUserActivityRepository,
            self.activity_manager,
            self.user_service,
            self.user_manager,
            InvitationService,
            self.invitation_manager,
            SqlChannelRepository,
            self.channel_repository,
            SqlThreadRepository,
            self.thread_repository,
            SqlTicketRepository,
            self.ticket_repository,
            SqlKnowledgeRepository,
            self.knowledge_repository,
            self.knowledge_service,
            self.knowledge_manager,
            SqlReplyRepository,
            self.reply_repository,
            self.channel_service,
            self.channel_manager,
            self.thread_service,
            self.thread_manager,
            self.ticket_service,
            self.ticket_manager,
            self.reply_service,
            self.reply_manager,
            SqlRoleRepository,
            self.role_repository,
            self.role_service,
            self.role_manager,
            SqlPermissionRepository,
            self.permission_repository,
            self.permission_service,
            self.permission_manager,
            UpdateUserAction,
            DeleteUserAction,
            RegisterUserAction,
            InviteUserAction,
            ResendInvitationAction,
            CompletePasswordSetupAction,
            RequestPasswordResetAction,
            CompletePasswordResetAction,
            LoginUserAction,
            LogoutUserAction,
            RunWorkflowAction,
            UpdateKnowledgeBaseAction,
            CreateKnowledgeSourceAction,
            UpdateKnowledgeSourceAction,
            DeleteKnowledgeSourceAction,
            SetKnowledgeSourceEnabledAction,
            RefreshKnowledgeSourceAction,
            CreateChannelAction,
            UpdateChannelAction,
            DeleteChannelAction,
            CreateThreadAction,
            CreateTicketAction,
            UpdateTicketAction,
            AddTicketMessageAction,
            UpdateThreadAction,
            DeleteThreadAction,
            CreateReplyAction,
            UpdateReplyAction,
            DeleteReplyAction,
            CreateRoleAction,
            UpdateRoleAction,
            DeleteRoleAction,
            SyncUserRolesAction,
            DetachUserRoleAction,
            CreatePermissionAction,
            UpdatePermissionAction,
            DeletePermissionAction,
            SyncRolePermissionsAction,
            DetachRolePermissionAction,
        ):
            self.provide(request_source, scope=Scope.REQUEST)

    def activity_manager(
        self,
        repository: SqlUserActivityRepository,
    ) -> ActivityManager:
        """Expose the activity repository through its application contract.

        Args:
            repository: SQL activity repository.

        Returns:
            The repository through the activity manager contract.
        """
        return repository

    def hasher(self) -> Hasher:
        """Provide the configured password hasher.

        Returns:
            The configured password hasher.
        """
        return BcryptHasher()

    def user_repository(
        self,
        repository: SqlUserRepository,
    ) -> UserRepository:
        """Expose the SQL repository through its contract.

        Args:
            repository: Repository dependency.

        Returns:
            The SQL repository through its contract.
        """
        return repository

    def user_service(
        self,
        repository: UserRepository,
        roles: RoleRepository,
        hasher: Hasher,
        events: EventDispatcher,
        config: Config,
        cache: Cache,
    ) -> UserService:
        """Build the user service with the shared cache.

        Args:
            repository: SQL user repository.
            roles: Role repository.
            hasher: Password hasher.
            events: Event dispatcher.
            config: Application settings.
            cache: Cache holding user snapshots.

        Returns:
            The user service bound to the shared cache.
        """
        return UserService(
            users=repository,
            hasher=hasher,
            events=events,
            roles=roles,
            config=config,
            cache=cache,
        )

    def invitation_manager(
        self,
        service: InvitationService,
    ) -> InvitationManager:
        """Expose the invitation service through its contract.

        Args:
            service: Invitation service supplied by the caller.

        Returns:
            The invitation service through its contract.
        """
        return service

    def user_manager(self, service: UserService) -> UserManager:
        """Expose the user service through its contract.

        Args:
            service: User service supplied by the caller.

        Returns:
            The user service through its contract.
        """
        return service

    def channel_repository(
        self,
        repository: SqlChannelRepository,
    ) -> ChannelRepository:
        """Expose the SQL channel repository through its contract.

        Args:
            repository: Repository dependency.

        Returns:
            The SQL repository through its contract.
        """
        return repository

    def thread_repository(
        self,
        repository: SqlThreadRepository,
    ) -> ThreadRepository:
        """Expose the SQL thread repository through its contract.

        Args:
            repository: Repository dependency.

        Returns:
            The SQL repository through its contract.
        """
        return repository

    def reply_repository(
        self,
        repository: SqlReplyRepository,
    ) -> ReplyRepository:
        """Expose the SQL reply repository through its contract.

        Args:
            repository: Repository dependency.

        Returns:
            The SQL repository through its contract.
        """
        return repository

    def channel_service(
        self,
        channels: ChannelRepository,
        events: EventDispatcher,
    ) -> ChannelService:
        """Build the channel service.

        Args:
            channels: Channel repository.
            events: Event dispatcher.

        Returns:
            The channel service bound to the repository.
        """
        return ChannelService(channels=channels, events=events)

    def channel_manager(self, service: ChannelService) -> ChannelManager:
        """Expose the channel service through its contract.

        Args:
            service: Channel service supplied by the caller.

        Returns:
            The channel service through its contract.
        """
        return service

    def thread_service(
        self,
        threads: ThreadRepository,
        channels: ChannelRepository,
        roles: RoleRepository,
        events: EventDispatcher,
    ) -> ThreadService:
        """Build the thread service.

        Args:
            threads: Thread repository.
            channels: Channel repository.
            roles: Role repository.
            events: Event dispatcher.

        Returns:
            The thread service bound to the repositories.
        """
        return ThreadService(
            threads=threads,
            channels=channels,
            roles=roles,
            events=events,
        )

    def thread_manager(self, service: ThreadService) -> ThreadManager:
        """Expose the thread service through its contract.

        Args:
            service: Thread service supplied by the caller.

        Returns:
            The thread service through its contract.
        """
        return service

    def ticket_repository(
        self,
        repository: SqlTicketRepository,
    ) -> TicketRepository:
        """Expose the SQL ticket repository through its contract.

        Args:
            repository: SQL ticket repository.

        Returns:
            The repository through the ticket repository contract.
        """
        return repository

    def ticket_service(
        self,
        tickets: TicketRepository,
        roles: RoleRepository,
        events: EventDispatcher,
    ) -> TicketService:
        """Build the ticket service with persistence and event dispatch.

        Args:
            tickets: Ticket repository.
            roles: Role repository used to validate assignees.
            events: Event dispatcher for ticket lifecycle events.

        Returns:
            The ticket service.
        """
        return TicketService(tickets, roles, events)

    def ticket_manager(self, service: TicketService) -> TicketManager:
        """Expose the ticket service through its application contract.

        Args:
            service: Ticket service.

        Returns:
            The service through the ticket manager contract.
        """
        return service

    def knowledge_repository(
        self,
        repository: SqlKnowledgeRepository,
    ) -> KnowledgeRepository:
        """Expose SQL knowledge persistence through its contract.

        Args:
            repository: SQL knowledge repository.

        Returns:
            The repository through the knowledge contract.
        """
        return repository

    def knowledge_service(
        self,
        repository: KnowledgeRepository,
    ) -> KnowledgeService:
        """Build the knowledge service.

        Args:
            repository: Knowledge persistence boundary.

        Returns:
            The application knowledge service.
        """
        return KnowledgeService(repository)

    def knowledge_manager(
        self,
        service: KnowledgeService,
    ) -> KnowledgeManager:
        """Expose the knowledge service through its use-case contract.

        Args:
            service: Knowledge service.

        Returns:
            The service through the knowledge manager contract.
        """
        return service

    def reply_service(
        self,
        replies: ReplyRepository,
        threads: ThreadManager,
        events: EventDispatcher,
    ) -> ReplyService:
        """Build the reply service.

        Args:
            replies: Reply repository.
            threads: Thread manager that scopes threads to the viewer.
            events: Event dispatcher.

        Returns:
            The reply service bound to the repositories.
        """
        return ReplyService(
            replies=replies,
            threads=threads,
            events=events,
        )

    def reply_manager(self, service: ReplyService) -> ReplyManager:
        """Expose the reply service through its contract.

        Args:
            service: Reply service supplied by the caller.

        Returns:
            The reply service through its contract.
        """
        return service

    def role_repository(
        self,
        repository: SqlRoleRepository,
    ) -> RoleRepository:
        """Expose the SQL role repository through its contract.

        Args:
            repository: Repository dependency.

        Returns:
            The SQL role repository through its contract.
        """
        return repository

    def role_service(
        self,
        roles: RoleRepository,
        users: UserRepository,
        events: EventDispatcher,
        cache: Cache,
    ) -> RoleService:
        """Build the role service.

        Args:
            roles: Role repository.
            users: User repository.
            events: Event dispatcher.
            cache: Cache holding user snapshots.

        Returns:
            The role service bound to the repositories.
        """
        return RoleService(
            roles=roles,
            users=users,
            events=events,
            cache=cache,
        )

    def role_manager(self, service: RoleService) -> RoleManager:
        """Expose the role service through its contract.

        Args:
            service: Role service supplied by the caller.

        Returns:
            The role service through its contract.
        """
        return service

    def permission_repository(
        self,
        repository: SqlPermissionRepository,
    ) -> PermissionRepository:
        """Expose the SQL permission repository through its contract.

        Args:
            repository: Repository dependency.

        Returns:
            The SQL permission repository through its contract.
        """
        return repository

    def permission_service(
        self,
        permissions: PermissionRepository,
        roles: RoleRepository,
        users: UserRepository,
        events: EventDispatcher,
        cache: Cache,
    ) -> PermissionService:
        """Build the permission service with the shared cache.

        Args:
            permissions: Permission repository.
            roles: Role repository.
            users: User repository.
            events: Event dispatcher.
            cache: Cache holding user snapshots.

        Returns:
            The permission service bound to the repositories.
        """
        return PermissionService(
            permissions=permissions,
            roles=roles,
            users=users,
            events=events,
            cache=cache,
        )

    def permission_manager(
        self,
        service: PermissionService,
    ) -> PermissionManager:
        """Expose the permission service through its contract.

        Args:
            service: Permission service supplied by the caller.

        Returns:
            The permission service through its contract.
        """
        return service
