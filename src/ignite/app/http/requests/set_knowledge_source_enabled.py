"""Knowledge-source availability request.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from ignite.app.http.requests.base import BaseRequest


class SetKnowledgeSourceEnabledRequest(BaseRequest):
    """Desired source availability state.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    enabled: bool
