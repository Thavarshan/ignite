"""Resource enum.

This module implements the resources permissions can target.
Permission names are prefixed with a resource value, as in
``users:read`` or ``channels:update``.
"""

from enum import StrEnum


class Resource(StrEnum):
    """A resource category a permission can be granted on.

    Permission names always start with a resource value, followed
    by a colon and an action, for example ``threads:create``.
    """

    USERS = "users"
    ROLES = "roles"
    PERMISSIONS = "permissions"
    CHANNELS = "channels"
    THREADS = "threads"
    REPLIES = "replies"
    WORKFLOWS = "workflows"
    TICKETS = "tickets"
    TICKET_NOTES = "ticket_notes"
    KNOWLEDGE_BASES = "knowledge_bases"
    KNOWLEDGE_SOURCES = "knowledge_sources"
