"""Broadcasting service provider.

This module implements the broadcasting service provider.
"""

from dishka import Provider, Scope

from ignite.app.broadcasting import LogBroadcaster
from ignite.app.contracts.broadcaster import Broadcaster


class BroadcastingServiceProvider(Provider):
    """Bind the realtime broadcaster.

    The realtime broadcaster is bound.
    """

    def __init__(self) -> None:
        """Bind the services this provider supplies.

        Each binding is registered with the container at its scope.
        """
        super().__init__()
        self.provide(self.broadcaster, scope=Scope.APP)

    def broadcaster(self) -> Broadcaster:
        """Provide the realtime broadcaster.

        Returns:
            The realtime broadcaster.
        """
        return LogBroadcaster()
