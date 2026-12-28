"""Helpers for the canonical permission catalog.

Descriptions are generated consistently from stable permission identifiers.
"""

from ignite.app.enums.permission_action import PermissionAction
from ignite.app.enums.resource import Resource


def permission_description_for(
    resource: Resource,
    action: PermissionAction,
) -> str:
    """Return the standard description for a resource/action pair.

    Permission names use the stable ``<resource>:<action>`` values. Their
    descriptions use the matching title-cased action and readable resource
    label, for example ``Read knowledge sources.``.
    """
    label = resource.value.replace("_", " ")
    return f"{action.value.capitalize()} {label}."
