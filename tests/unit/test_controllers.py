"""Tests for HTTP controllers."""

from sqlalchemy.ext.asyncio import AsyncSession

from ignite.app.ai.models.model_catalog import ModelCatalog
from ignite.app.http.controllers.model import ModelController
from ignite.app.http.controllers.user import UserController
from ignite.app.http.requests.paginate import PaginateRequest
from ignite.app.policies import UserPolicy
from ignite.app.policies.access import attach_permissions
from ignite.app.support.repository import Config
from tests.unit.fakes import RecordingDispatcher, build_user_service


async def test_user_controller_index(
    session: AsyncSession,
    dispatcher: RecordingDispatcher,
) -> None:
    """Serialise every user into the collection resource."""
    service = build_user_service(session, dispatcher)
    user = await service.create(
        name="Ada",
        email="ada@example.com",
        password="password123",
    )

    attach_permissions(
        user,
        roles=["user"],
        permissions=["users:read"],
    )
    resource = await UserController().index(
        user,
        service,
        PaginateRequest(),
        UserPolicy(),
    )

    assert len(resource.data) == 1
    assert resource.data[0].email == "ada@example.com"


async def test_model_controller_index() -> None:
    """Serialise the configured model catalog."""
    catalog = ModelCatalog(
        Config(
            {
                "models": {
                    "default": "gpt-4o-mini",
                    "catalog": [
                        {
                            "id": "gpt-4o-mini",
                            "name": "GPT-4o mini",
                            "provider": "openai",
                        },
                    ],
                },
            },
        ),
    )

    resource = await ModelController().index(catalog)

    assert resource.default == "gpt-4o-mini"
    assert resource.data[0].id == "gpt-4o-mini"
    assert resource.data[0].capabilities == ["chat"]
