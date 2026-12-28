"""Authorization policy for registered knowledge sources.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from ignite.app.enums.resource import Resource
from ignite.app.policies.shared_record import SharedRecordPolicy


class KnowledgeSourcePolicy(SharedRecordPolicy):
    """Require source permissions for source and document lifecycle access.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    resource = Resource.KNOWLEDGE_SOURCES
