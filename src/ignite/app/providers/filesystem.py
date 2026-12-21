"""Filesystem service provider.

This module implements the filesystem service provider.
"""

from dishka import Provider, Scope

from ignite.app.filesystem.storage import Storage


class FilesystemServiceProvider(Provider):
    """Bind the storage manager that resolves the configured disks.

    The storage manager is bound once for the application.
    """

    def __init__(self) -> None:
        """Bind the services this provider supplies.

        Each binding is registered with the container at its scope.
        """
        super().__init__()
        self.provide(Storage, scope=Scope.APP)
