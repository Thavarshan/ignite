"""Workflow controller.

This module implements the workflow controller.
"""

from typing import Annotated
from uuid import UUID

from dishka import FromDishka
from fastapi import Header, Query

from ignite.app.actions.run_workflow import RunWorkflowAction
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

    async def store(
        self,
        request: RunWorkflowRequest,
        current: FromDishka[User],
        action: FromDishka[RunWorkflowAction],
        policy: FromDishka[WorkflowRunPolicy],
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
            idempotency_key: Key that makes retries return the same run.

        Returns:
            A workflow run and return its run identifier.
        """
        self.authorize(policy.create(current))
        run_id = await action.execute(
            prompt=request.prompt,
            model=request.model,
            user_id=current.id,
            idempotency_key=idempotency_key or None,
        )
        return WorkflowRunResource(run_id=str(run_id))

    async def show(
        self,
        run_id: UUID,
        current: FromDishka[User],
        workflows: FromDishka[WorkflowManager],
        policy: FromDishka[WorkflowRunPolicy],
    ) -> WorkflowRunResource:
        """Show a workflow run owned by the authenticated user.

        Args:
            run_id: Identifier of the workflow run.
            current: Authenticated user.
            workflows: Workflow manager that reads runs.
            policy: WorkflowRunPolicy used for authorization.

        Returns:
            A workflow run owned by the authenticated user.
        """
        record = require_found(
            await workflows.find(run_id),
            lambda: WorkflowRunNotFoundError(str(run_id)),
        )
        self.authorize(policy.view(current, record))
        return WorkflowRunResource.from_record(record)
