"""Version 1 API route definitions.

Each entry maps an HTTP verb and path to a controller action, for example
``(UserController, "index")``. Per-route middleware is attached Laravel-style
with ``.middleware(...)``: ``authenticate`` protects a route and ``throttle``
rate-limits it.
"""

from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter, status

from ignite.app.auth.guards import authenticate
from ignite.app.http.controllers.auth import AuthController
from ignite.app.http.controllers.channel import ChannelController
from ignite.app.http.controllers.knowledge_base import KnowledgeBaseController
from ignite.app.http.controllers.knowledge_document import (
    KnowledgeDocumentController,
)
from ignite.app.http.controllers.knowledge_source import (
    KnowledgeSourceController,
)
from ignite.app.http.controllers.knowledge_source_enabled import (
    KnowledgeSourceEnabledController,
)
from ignite.app.http.controllers.knowledge_source_refresh import (
    KnowledgeSourceRefreshController,
)
from ignite.app.http.controllers.model import ModelController
from ignite.app.http.controllers.password_reset import PasswordResetController
from ignite.app.http.controllers.password_setup import PasswordSetupController
from ignite.app.http.controllers.permission import PermissionController
from ignite.app.http.controllers.reply import ReplyController
from ignite.app.http.controllers.role import RoleController
from ignite.app.http.controllers.role_permission import RolePermissionController
from ignite.app.http.controllers.thread import ThreadController
from ignite.app.http.controllers.ticket import TicketController
from ignite.app.http.controllers.user import UserController
from ignite.app.http.controllers.user_permission import UserPermissionController
from ignite.app.http.controllers.user_role import UserRoleController
from ignite.app.http.controllers.workflow import WorkflowController
from ignite.app.http.middleware.throttle import (
    throttle,
    throttle_invitations,
    throttle_writes,
)
from ignite.routes.route import Route

router = APIRouter(route_class=DishkaRoute)
routes = Route(router)

routes.post(
    "/register",
    (AuthController, "register"),
    status_code=status.HTTP_201_CREATED,
).middleware(throttle)
routes.post("/login", (AuthController, "login")).middleware(throttle)
routes.post(
    "/password/forgot",
    (PasswordResetController, "request"),
    status_code=status.HTTP_202_ACCEPTED,
).middleware(throttle)
routes.post(
    "/password/reset",
    (PasswordResetController, "reset"),
    status_code=status.HTTP_204_NO_CONTENT,
).middleware(throttle)
routes.get("/me", (AuthController, "me")).middleware(authenticate)
routes.get("/models", (ModelController, "index")).middleware(authenticate)
routes.get(
    "/knowledge/base",
    (KnowledgeBaseController, "show"),
).middleware(authenticate)
routes.put(
    "/knowledge/base",
    (KnowledgeBaseController, "update"),
).middleware(authenticate, throttle_writes)
routes.get(
    "/knowledge/sources",
    (KnowledgeSourceController, "index"),
).middleware(authenticate)
routes.post(
    "/knowledge/sources",
    (KnowledgeSourceController, "store"),
    status_code=status.HTTP_201_CREATED,
).middleware(authenticate, throttle)
routes.get(
    "/knowledge/sources/{source_id}",
    (KnowledgeSourceController, "show"),
).middleware(authenticate)
routes.put(
    "/knowledge/sources/{source_id}",
    (KnowledgeSourceController, "update"),
).middleware(authenticate, throttle_writes)
routes.get(
    "/knowledge/sources/{source_id}/documents",
    (KnowledgeDocumentController, "index"),
).middleware(authenticate)
routes.put(
    "/knowledge/sources/{source_id}/enabled",
    (KnowledgeSourceEnabledController, "update"),
).middleware(authenticate, throttle_writes)
routes.post(
    "/knowledge/sources/{source_id}/refresh",
    (KnowledgeSourceRefreshController, "refresh"),
    status_code=status.HTTP_202_ACCEPTED,
).middleware(authenticate, throttle_writes)
routes.delete(
    "/knowledge/sources/{source_id}",
    (KnowledgeSourceController, "destroy"),
    status_code=status.HTTP_204_NO_CONTENT,
).middleware(authenticate, throttle_writes)
routes.get("/workflows/runs", (WorkflowController, "index")).middleware(
    authenticate,
)
routes.post(
    "/workflows/runs",
    (WorkflowController, "store"),
    status_code=status.HTTP_202_ACCEPTED,
).middleware(throttle, authenticate)
routes.get("/workflows/runs/{run_id}", (WorkflowController, "show")).middleware(
    authenticate,
)
routes.post(
    "/workflows/runs/{run_id}/cancel",
    (WorkflowController, "cancel"),
).middleware(authenticate, throttle_writes)
routes.get(
    "/tickets/{ticket_id}/workflow-runs",
    (WorkflowController, "ticket_runs"),
).middleware(authenticate)
routes.post(
    "/logout",
    (AuthController, "logout"),
    status_code=status.HTTP_204_NO_CONTENT,
).middleware(authenticate)

routes.get("/users", (UserController, "index")).middleware(authenticate)
routes.post(
    "/users",
    (UserController, "store"),
    status_code=status.HTTP_201_CREATED,
).middleware(authenticate, throttle_invitations)
routes.post(
    "/password/setup",
    (PasswordSetupController, "store"),
    status_code=status.HTTP_204_NO_CONTENT,
).middleware(throttle)
routes.post(
    "/users/{username}/invitation",
    (UserController, "resend_invitation"),
    status_code=status.HTTP_204_NO_CONTENT,
).middleware(authenticate, throttle_invitations)
routes.get("/users/{username}", (UserController, "show")).middleware(
    authenticate,
)
routes.get(
    "/users/{username}/activity",
    (UserController, "activity"),
).middleware(authenticate)
routes.put("/users/{username}", (UserController, "update")).middleware(
    authenticate, throttle_writes
)
routes.delete(
    "/users/{username}",
    (UserController, "destroy"),
    status_code=status.HTTP_204_NO_CONTENT,
).middleware(authenticate, throttle_writes)

routes.get("/users/{username}/roles", (UserRoleController, "index")).middleware(
    authenticate,
)
routes.put("/users/{username}/roles", (UserRoleController, "sync")).middleware(
    authenticate, throttle_writes
)
routes.delete(
    "/users/{username}/roles/{role_id}",
    (UserRoleController, "detach"),
    status_code=status.HTTP_204_NO_CONTENT,
).middleware(authenticate, throttle_writes)

routes.get("/roles", (RoleController, "index")).middleware(authenticate)
routes.post(
    "/roles",
    (RoleController, "store"),
    status_code=status.HTTP_201_CREATED,
).middleware(throttle, authenticate)
routes.get("/roles/{role_id}", (RoleController, "show")).middleware(
    authenticate,
)
routes.put("/roles/{role_id}", (RoleController, "update")).middleware(
    authenticate, throttle_writes
)
routes.delete(
    "/roles/{role_id}",
    (RoleController, "destroy"),
    status_code=status.HTTP_204_NO_CONTENT,
).middleware(authenticate, throttle_writes)

routes.get(
    "/roles/{role_id}/permissions",
    (RolePermissionController, "index"),
).middleware(authenticate)
routes.put(
    "/roles/{role_id}/permissions",
    (RolePermissionController, "sync"),
).middleware(authenticate, throttle_writes)
routes.delete(
    "/roles/{role_id}/permissions/{permission_id}",
    (RolePermissionController, "detach"),
    status_code=status.HTTP_204_NO_CONTENT,
).middleware(authenticate, throttle_writes)

routes.get(
    "/users/{username}/permissions",
    (UserPermissionController, "index"),
).middleware(authenticate)

routes.get("/permissions", (PermissionController, "index")).middleware(
    authenticate,
)
routes.post(
    "/permissions",
    (PermissionController, "store"),
    status_code=status.HTTP_201_CREATED,
).middleware(throttle, authenticate)
routes.get(
    "/permissions/options",
    (PermissionController, "options"),
).middleware(authenticate)
routes.get(
    "/permissions/{permission_id}",
    (PermissionController, "show"),
).middleware(authenticate)
routes.put(
    "/permissions/{permission_id}",
    (PermissionController, "update"),
).middleware(authenticate, throttle_writes)
routes.delete(
    "/permissions/{permission_id}",
    (PermissionController, "destroy"),
    status_code=status.HTTP_204_NO_CONTENT,
).middleware(authenticate, throttle_writes)

routes.get("/channels", (ChannelController, "index")).middleware(authenticate)
routes.post(
    "/channels",
    (ChannelController, "store"),
    status_code=status.HTTP_201_CREATED,
).middleware(throttle, authenticate)
routes.get("/channels/{channel_slug}", (ChannelController, "show")).middleware(
    authenticate,
)
routes.put(
    "/channels/{channel_slug}",
    (ChannelController, "update"),
).middleware(authenticate, throttle_writes)
routes.delete(
    "/channels/{channel_slug}",
    (ChannelController, "destroy"),
    status_code=status.HTTP_204_NO_CONTENT,
).middleware(authenticate, throttle_writes)

routes.get(
    "/channels/{channel_slug}/threads",
    (ThreadController, "index"),
).middleware(authenticate)
routes.post(
    "/channels/{channel_slug}/threads",
    (ThreadController, "store"),
    status_code=status.HTTP_201_CREATED,
).middleware(throttle, authenticate)
routes.get("/threads/{thread_slug}", (ThreadController, "show")).middleware(
    authenticate,
)
routes.put("/threads/{thread_slug}", (ThreadController, "update")).middleware(
    authenticate, throttle_writes
)
routes.delete(
    "/threads/{thread_slug}",
    (ThreadController, "destroy"),
    status_code=status.HTTP_204_NO_CONTENT,
).middleware(authenticate, throttle_writes)

routes.get("/tickets", (TicketController, "index")).middleware(authenticate)
routes.post(
    "/tickets",
    (TicketController, "store"),
    status_code=status.HTTP_201_CREATED,
).middleware(throttle, authenticate)
routes.get("/tickets/{ticket_id}", (TicketController, "show")).middleware(
    authenticate,
)
routes.patch(
    "/tickets/{ticket_id}",
    (TicketController, "update"),
).middleware(authenticate, throttle_writes)
routes.get(
    "/tickets/{ticket_id}/messages",
    (TicketController, "messages"),
).middleware(authenticate)
routes.post(
    "/tickets/{ticket_id}/messages",
    (TicketController, "add_message"),
    status_code=status.HTTP_201_CREATED,
).middleware(authenticate, throttle_writes)
routes.get(
    "/tickets/{ticket_id}/history",
    (TicketController, "history"),
).middleware(authenticate)

routes.get(
    "/threads/{thread_slug}/replies",
    (ReplyController, "index"),
).middleware(authenticate)
routes.post(
    "/threads/{thread_slug}/replies",
    (ReplyController, "store"),
    status_code=status.HTTP_201_CREATED,
).middleware(throttle, authenticate)
routes.get("/replies/{reply_id}", (ReplyController, "show")).middleware(
    authenticate,
)
routes.put("/replies/{reply_id}", (ReplyController, "update")).middleware(
    authenticate, throttle_writes
)
routes.delete(
    "/replies/{reply_id}",
    (ReplyController, "destroy"),
    status_code=status.HTTP_204_NO_CONTENT,
).middleware(authenticate, throttle_writes)
