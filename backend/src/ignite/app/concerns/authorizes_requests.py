"""Request authorization concern for controllers.

This module implements the request authorization concern for controllers.
"""

from ignite.app.exceptions import ForbiddenError


class AuthorizesRequests:
    """Turn policy decisions into HTTP responses, as Laravel controllers do.

    Controllers receive their policies from the container and pass each
    decision to ``authorize``, for example ``self.authorize(policy.view(user,
    record))``.
    """

    def authorize(self, allowed: bool) -> None:
        """Raise ``ForbiddenError`` unless the policy decision allows access.

        Args:
            allowed: Result of the policy check.
        """
        if not allowed:
            raise ForbiddenError
