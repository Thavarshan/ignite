"""Base HTTP controller.

This module implements the base HTTP controller.
"""

from ignite.app.concerns import AuthorizesRequests


class Controller(AuthorizesRequests):
    """Base controller shared by HTTP controllers.

    Controllers receive their policies and actions from the container and
    authorize requests through ``AuthorizesRequests``.
    """
