"""Authorization policy for application knowledge-base metadata.

This module documents the knowledge source lifecycle and provenance boundary.
"""

from ignite.app.enums.resource import Resource
from ignite.app.policies.shared_record import SharedRecordPolicy


class KnowledgeBasePolicy(SharedRecordPolicy):
    """Require knowledge-base permissions to inspect or edit metadata.

    Its public contract keeps source ownership and lifecycle explicit.
    """

    resource = Resource.KNOWLEDGE_BASES
