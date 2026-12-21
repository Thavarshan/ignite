"""Application bootstrap.

The composition root is exported from here, while the startup code lives in
``container_factory.py``, ``app.py``, and ``providers.py``.
"""

from ignite.bootstrap.container_factory import create_container

__all__ = ["create_container"]
