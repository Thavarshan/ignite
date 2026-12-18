"""Tests for the filesystem disks and the storage manager."""

from pathlib import Path
from typing import Any

import pytest

from ignite.app.exceptions import (
    DiskUrlUnavailableError,
    InvalidConfigError,
    InvalidPathError,
)
from ignite.app.filesystem.local_disk import LocalDisk
from ignite.app.filesystem.storage import Storage
from ignite.app.foundation.loader import PROJECT_ROOT
from ignite.app.support.repository import Config
from ignite.bootstrap import create_container


def make_config(tmp_path: Path, **disks: dict[str, Any]) -> Config:
    """Build configuration with the given disks under ``tmp_path``."""
    configured: dict[str, Any] = {}
    for name, settings in disks.items():
        configured[name] = {"driver": "local", "root": str(tmp_path / name)}
        configured[name].update(settings)
    return Config(
        {
            "filesystems": {
                "default": "private",
                "disks": configured,
            },
        },
    )


def make_disk(tmp_path: Path, base_url: str | None = None) -> LocalDisk:
    """Build a local disk rooted in ``tmp_path``."""
    return LocalDisk(name="test", root=tmp_path.resolve(), base_url=base_url)


def test_put_and_get_round_trip_bytes_and_text(tmp_path: Path) -> None:
    """Store bytes and text, and read both back as bytes."""
    disk = make_disk(tmp_path)

    disk.put("notes.txt", "héllo")
    disk.put("raw.bin", b"\x00\x01")

    assert disk.get("notes.txt") == "héllo".encode()
    assert disk.get("raw.bin") == b"\x00\x01"


def test_put_creates_nested_folders(tmp_path: Path) -> None:
    """Create the folders a nested path needs."""
    disk = make_disk(tmp_path)

    disk.put("avatars/2026/ada.png", b"png")

    assert (tmp_path / "avatars" / "2026" / "ada.png").read_bytes() == b"png"


def test_exists_and_delete_report_what_happened(tmp_path: Path) -> None:
    """Report whether a file exists, and whether delete removed it."""
    disk = make_disk(tmp_path)
    disk.put("a.txt", b"a")

    assert disk.exists("a.txt")
    assert disk.delete("a.txt")
    assert not disk.exists("a.txt")
    assert not disk.delete("a.txt")


def test_get_missing_file_raises(tmp_path: Path) -> None:
    """Raise FileNotFoundError for a file that was never stored."""
    with pytest.raises(FileNotFoundError):
        make_disk(tmp_path).get("missing.txt")


def test_path_returns_the_absolute_location(tmp_path: Path) -> None:
    """Return the absolute location of a stored file."""
    disk = make_disk(tmp_path)

    assert disk.path("a/b.txt") == tmp_path.resolve() / "a" / "b.txt"


@pytest.mark.parametrize(
    "path",
    ["", "../escape.txt", "a/../../escape.txt", "/etc/passwd", "."],
)
def test_paths_that_leave_the_root_are_rejected(
    tmp_path: Path, path: str
) -> None:
    """Refuse empty, absolute and traversing paths."""
    disk = make_disk(tmp_path)

    with pytest.raises(InvalidPathError):
        disk.put(path, b"x")


def test_url_is_built_from_the_base_url(tmp_path: Path) -> None:
    """Build a public URL with the path encoded."""
    disk = make_disk(tmp_path, base_url="http://app.test/storage/")

    assert disk.url("avatars/ada one.png") == (
        "http://app.test/storage/avatars/ada%20one.png"
    )


def test_url_is_refused_for_a_private_disk(tmp_path: Path) -> None:
    """Refuse a URL for a disk that is not served publicly."""
    with pytest.raises(DiskUrlUnavailableError):
        make_disk(tmp_path).url("a.txt")


def test_storage_returns_the_default_disk_and_reuses_it(tmp_path: Path) -> None:
    """Resolve the default disk and return the same instance next time."""
    storage = Storage(make_config(tmp_path, private={}))

    first = storage.disk()

    assert storage.disk("private") is first
    assert isinstance(first, LocalDisk)
    assert first.name == "private"


def test_storage_builds_public_disks_with_urls(tmp_path: Path) -> None:
    """Build a public disk that has a URL."""
    storage = Storage(
        make_config(tmp_path, public={"url": "http://app.test/storage"}),
    )

    disk = storage.disk("public")

    assert disk.url("a.txt") == "http://app.test/storage/a.txt"


def test_storage_rejects_unknown_disks(tmp_path: Path) -> None:
    """Refuse a disk that is not configured."""
    storage = Storage(make_config(tmp_path, private={}))

    with pytest.raises(InvalidConfigError):
        storage.disk("elsewhere")


def test_storage_rejects_other_drivers(tmp_path: Path) -> None:
    """Refuse a disk that uses a driver other than local."""
    storage = Storage(
        Config(
            {
                "filesystems": {
                    "default": "cloud",
                    "disks": {"cloud": {"driver": "s3", "root": "x"}},
                },
            },
        ),
    )

    with pytest.raises(InvalidConfigError):
        storage.disk()


def test_relative_roots_resolve_from_the_backend() -> None:
    """Resolve the shipped disks from the backend directory."""
    storage = Storage(
        Config(
            {
                "filesystems": {
                    "default": "local",
                    "disks": {
                        "local": {
                            "driver": "local",
                            "root": "storage/app/private",
                        },
                    },
                },
            },
        ),
    )

    disk = storage.disk()

    assert isinstance(disk, LocalDisk)
    assert disk.root == (PROJECT_ROOT / "storage" / "app" / "private").resolve()


async def test_container_provides_the_storage_manager() -> None:
    """Bind one storage manager for the application."""
    container = create_container()
    try:
        storage = await container.get(Storage)
    finally:
        await container.close()

    assert isinstance(storage, Storage)
