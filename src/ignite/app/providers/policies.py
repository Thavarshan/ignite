"""Authorization policy service provider.

This module implements the authorization policy service provider.
"""

from dishka import Provider, Scope

from ignite.app.policies import (
    ChannelPolicy,
    KnowledgeBasePolicy,
    KnowledgeSourcePolicy,
    PermissionPolicy,
    ReplyPolicy,
    RolePolicy,
    ThreadPolicy,
    TicketPolicy,
    UserPolicy,
    WorkflowRunPolicy,
)


class PolicyServiceProvider(Provider):
    """Bind the authorization policies injected into controllers.

    The authorization policies injected into controllers are bound. Policies
    are stateless, so one instance of each is shared across requests.
    """

    def __init__(self) -> None:
        """Bind the services this provider supplies.

        Each binding is registered with the container at its scope.
        """
        super().__init__()
        self.provide(self.channel_policy, scope=Scope.APP)
        self.provide(self.knowledge_base_policy, scope=Scope.APP)
        self.provide(self.knowledge_source_policy, scope=Scope.APP)
        self.provide(self.permission_policy, scope=Scope.APP)
        self.provide(self.reply_policy, scope=Scope.APP)
        self.provide(self.role_policy, scope=Scope.APP)
        self.provide(self.thread_policy, scope=Scope.APP)
        self.provide(self.ticket_policy, scope=Scope.APP)
        self.provide(self.user_policy, scope=Scope.APP)
        self.provide(self.workflow_run_policy, scope=Scope.APP)

    def channel_policy(self) -> ChannelPolicy:
        """Provide the channel policy.

        Returns:
            The channel policy.
        """
        return ChannelPolicy()

    def knowledge_base_policy(self) -> KnowledgeBasePolicy:
        """Provide the knowledge-base policy.

        Returns:
            The knowledge-base policy.
        """
        return KnowledgeBasePolicy()

    def knowledge_source_policy(self) -> KnowledgeSourcePolicy:
        """Provide the knowledge-source policy.

        Returns:
            The knowledge-source policy.
        """
        return KnowledgeSourcePolicy()

    def permission_policy(self) -> PermissionPolicy:
        """Provide the permission policy.

        Returns:
            The permission policy.
        """
        return PermissionPolicy()

    def reply_policy(self) -> ReplyPolicy:
        """Provide the reply policy.

        Returns:
            The reply policy.
        """
        return ReplyPolicy()

    def role_policy(self) -> RolePolicy:
        """Provide the role policy.

        Returns:
            The role policy.
        """
        return RolePolicy()

    def thread_policy(self) -> ThreadPolicy:
        """Provide the thread policy.

        Returns:
            The thread policy.
        """
        return ThreadPolicy()

    def ticket_policy(self) -> TicketPolicy:
        """Provide the ticket policy.

        Returns:
            The ticket policy.
        """
        return TicketPolicy()

    def user_policy(self) -> UserPolicy:
        """Provide the user policy.

        Returns:
            The user policy.
        """
        return UserPolicy()

    def workflow_run_policy(self) -> WorkflowRunPolicy:
        """Provide the workflow run policy.

        Returns:
            The workflow run policy.
        """
        return WorkflowRunPolicy()
