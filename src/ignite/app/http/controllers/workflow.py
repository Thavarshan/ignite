"""Workflow controller.

This module implements the workflow controller.
"""

from typing import Annotated
from uuid import UUID

from dishka import FromDishka
from fastapi import Header, Query

from ignite.app.actions.run_workflow import RunWorkflowAction
from ignite.app.contracts.ticket_manager import TicketManager
from ignite.app.contracts.workflow_manager import WorkflowManager
from ignite.app.exceptions.workflow_run_not_found_error import (
    WorkflowRunNotFoundError,
)
from ignite.app.http.controllers.controller import Controller
from ignite.app.http.requests.paginate import PaginateRequest
from ignite.app.http.requests.run_workflow import RunWorkflowRequest
from ignite.app.http.resources.workflow_run import WorkflowRunResource
from ignite.app.http.resources.workflow_runs import WorkflowRunsResource
from ignite.app.models.user import User
from ignite.app.policies.ticket import TicketPolicy
from ignite.app.policies.workflow_run import WorkflowRunPolicy
from ignite.app.support.lookup import require_found


class WorkflowController(Controller):
    """Handle AI workflow run requests.

    The AI workflow run requests is handled.
    """

    async def index(
        self,
        current: FromDishka[User],
        workflows: FromDishka[WorkflowManager],
        policy: FromDishka[WorkflowRunPolicy],
        page: Annotated[PaginateRequest, Query()],
    ) -> WorkflowRunsResource:
        """List one page of the authenticated user's workflow runs.

        Args:
            current: Authenticated user.
            workflows: Workflow manager that reads runs.
            policy: WorkflowRunPolicy used to authorize listing.
            page: Pagination query parameters.

        Returns:
            The requested page of the user's runs, newest first.
        """
        self.authorize(policy.view_any(current))
        return WorkflowRunsResource(
            data=[
                WorkflowRunResource.from_record(record)
                for record in await workflows.for_user(
                    current.id,
                    page.page(),
                )
            ],
        )

    async def store(  # noqa: PLR0913, PLR0917
        self,
        request: RunWorkflowRequest,
        current: FromDishka[User],
        action: FromDishka[RunWorkflowAction],
        policy: FromDishka[WorkflowRunPolicy],
        tickets: FromDishka[TicketManager],
        ticket_policy: FromDishka[TicketPolicy],
        idempotency_key: Annotated[
            str | None,
            Header(alias="Idempotency-Key", max_length=255),
        ] = None,
    ) -> WorkflowRunResource:
        """Queue a workflow run and return its run identifier.

        Args:
            request: Incoming HTTP request.
            current: Authenticated user.
            action: Action to perform.
            policy: WorkflowRunPolicy used to authorize run creation.
            tickets: Ticket manager used to resolve support context.
            ticket_policy: Policy authorizing access to support context.
            idempotency_key: Key that makes retries return the same run.

        Returns:
            A workflow run and return its run identifier.
        """
        self.authorize(policy.create(current))
        ticket_id = request.ticket_id
        conversation_id = None
        if ticket_id is not None:
            ticket = await tickets.get(ticket_id)
            self.authorize(ticket_policy.view(current, ticket))
            conversation_id = ticket.conversation.id
        run_id = await action.execute(
            prompt=request.prompt,
            model=request.model,
            user_id=current.id,
            idempotency_key=idempotency_key or None,
            purpose=request.purpose,
            input_data=request.input_data,
            ticket_id=ticket_id,
            conversation_id=conversation_id,
            prompt_version=request.prompt_version,
        )
        return WorkflowRunResource(run_id=str(run_id))

    async def show(
        self,
        run_id: UUID,
        current: FromDishka[User],
        workflows: FromDishka[WorkflowManager],
        policy: FromDishka[WorkflowRunPolicy],
        tickets: FromDishka[TicketManager],
        ticket_policy: FromDishka[TicketPolicy],
    ) -> WorkflowRunResource:
        """Show a workflow run owned by the authenticated user.

        Args:
            run_id: Identifier of the workflow run.
            current: Authenticated user.
            workflows: Workflow manager that reads runs.
            policy: WorkflowRunPolicy used for authorization.
            tickets: Ticket manager used to resolve the associated ticket.
            ticket_policy: Policy authorizing access to the associated ticket.

        Returns:
            A workflow run owned by the authenticated user.
        """
        record = require_found(
            await workflows.find(run_id),
            lambda: WorkflowRunNotFoundError(str(run_id)),
        )
        ticket_access = False
        if record.ticket_id is not None:
            ticket = await tickets.get(record.ticket_id)
            ticket_access = ticket_policy.view(current, ticket)
        self.authorize(
            policy.view(current, record, ticket_access=ticket_access),
        )
        return WorkflowRunResource.from_record(record)

    async def ticket_runs(
        self,
        ticket_id: int,
        current: FromDishka[User],
        workflows: FromDishka[WorkflowManager],
        tickets: FromDishka[TicketManager],
        workflow_policy: FromDishka[WorkflowRunPolicy],
        ticket_policy: FromDishka[TicketPolicy],
    ) -> WorkflowRunsResource:
        """List safe workflow history for a visible support ticket.

        Args:
            ticket_id: Support ticket identifier.
            current: Authenticated user.
            workflows: Workflow manager that reads runs.
            tickets: Ticket manager used to resolve ticket visibility.
            workflow_policy: Policy authorizing workflow history access.
            ticket_policy: Policy authorizing access to the ticket.

        Returns:
            Authorized runs associated with the ticket.
        """
        self.authorize(workflow_policy.view_any(current))
        ticket = await tickets.get(ticket_id)
        self.authorize(ticket_policy.view(current, ticket))
        return WorkflowRunsResource(
            data=[
                WorkflowRunResource.from_record(record)
                for record in await workflows.for_ticket(ticket_id)
            ],
        )

    async def cancel(
        self,
        run_id: UUID,
        current: FromDishka[User],
        workflows: FromDishka[WorkflowManager],
        policy: FromDishka[WorkflowRunPolicy],
    ) -> WorkflowRunResource:
        """Cancel a queued run owned by the authenticated user.

        Args:
            run_id: Workflow run identifier.
            current: Authenticated user.
            workflows: Workflow manager that cancels queued records.
            policy: Workflow run policy used for authorization.

        Returns:
            The run after its cancellation transition.
        """
        record = require_found(
            await workflows.find(run_id),
            lambda: WorkflowRunNotFoundError(str(run_id)),
        )
        self.authorize(policy.cancel(current, record))
        cancelled = await workflows.cancel(run_id, user_id=record.user_id)
        return WorkflowRunResource.from_record(cancelled)
