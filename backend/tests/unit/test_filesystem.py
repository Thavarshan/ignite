"""Tests for the filesystem disks and the storage manager."""

from pathlib import Path
from typing import Any

import pytest
from botocore.exceptions import ClientError

from ignite.app.exceptions import (
    DiskUrlUnavailableError,
    InvalidConfigError,
    InvalidPathError,
    UnsupportedDiskOperationError,
)
from ignite.app.filesystem.local_disk import LocalDisk
from ignite.app.filesystem.s3_disk import S3Disk
from ignite.app.filesystem.storage import Storage
from ignite.app.foundation.loader import PROJECT_ROOT
from ignite.app.support.repository import Config
from ignite.bootstrap import create_container


class FakeS3Client:
    """Keep S3 objects in memory, answering with the boto3 method names."""

    def __init__(self) -> None:
        """Start with no objects."""
        self.objects: dict[str, bytes] = {}

    def put_object(self, *, Bucket: str, Key: str, Body: bytes) -> None:  # noqa: N803
        """Store ``Body`` under ``Key``."""
        self.objects[f"{Bucket}/{Key}"] = Body

    def get_object(self, *, Bucket: str, Key: str) -> dict[str, Any]:  # noqa: N803
        """Return the stored object, or raise a missing-object error."""
        return {"Body": _Body(self._fetch(Bucket, Key))}

    def head_object(self, *, Bucket: str, Key: str) -> None:  # noqa: N803
        """Raise a missing-object error unless ``Key`` is stored."""
        self._fetch(Bucket, Key)

    def delete_object(self, *, Bucket: str, Key: str) -> None:  # noqa: N803
        """Remove ``Key`` from the bucket."""
        self.objects.pop(f"{Bucket}/{Key}", None)

    def _fetch(self, bucket: str, key: str) -> bytes:
        """Return the stored bytes, or raise a missing-object error."""
        if f"{bucket}/{key}" not in self.objects:
            raise ClientError({"Error": {"Code": "NoSuchKey"}}, "GetObject")
        return self.objects[f"{bucket}/{key}"]


class _Body:
    """Read the stored bytes like a boto3 streaming body."""

    def __init__(self, data: bytes) -> None:
        """Keep ``data`` for reading."""
        self._data = data

    def read(self) -> bytes:
        """Return the stored bytes."""
        return self._data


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


def make_s3_disk(base_url: str | None = None) -> tuple[S3Disk, FakeS3Client]:
    """Build an S3 disk backed by an in-memory client."""
    client = FakeS3Client()
    disk = S3Disk(
        name="cloud", bucket="ignite", client=client, base_url=base_url
    )
    return disk, client


async def test_put_and_get_round_trip_bytes_and_text(tmp_path: Path) -> None:
    """Store bytes and text, and read both back as bytes."""
    disk = make_disk(tmp_path)

    await disk.put("notes.txt", "héllo")
    await disk.put("raw.bin", b"\x00\x01")

    assert await disk.get("notes.txt") == "héllo".encode()
    assert await disk.get("raw.bin") == b"\x00\x01"


async def test_put_creates_nested_folders(tmp_path: Path) -> None:
    """Create the folders a nested path needs."""
    disk = make_disk(tmp_path)

    await disk.put("avatars/2026/ada.png", b"png")

    assert (tmp_path / "avatars" / "2026" / "ada.png").read_bytes() == b"png"


async def test_exists_and_delete_report_what_happened(tmp_path: Path) -> None:
    """Report whether a file exists, and whether delete removed it."""
    disk = make_disk(tmp_path)
    await disk.put("a.txt", b"a")

    assert await disk.exists("a.txt")
    assert await disk.delete("a.txt")
    assert not await disk.exists("a.txt")
    assert not await disk.delete("a.txt")


async def test_get_missing_file_raises(tmp_path: Path) -> None:
    """Raise FileNotFoundError for a file that was never stored."""
    with pytest.raises(FileNotFoundError):
        await make_disk(tmp_path).get("missing.txt")


def test_path_returns_the_absolute_location(tmp_path: Path) -> None:
    """Return the absolute location of a stored file."""
    disk = make_disk(tmp_path)

    assert disk.path("a/b.txt") == tmp_path.resolve() / "a" / "b.txt"


@pytest.mark.parametrize(
    "path",
    ["", "../escape.txt", "a/../../escape.txt", "/etc/passwd", "."],
)
async def test_paths_that_leave_the_root_are_rejected(
    tmp_path: Path,
    path: str,
) -> None:
    """Refuse empty, absolute and traversing paths."""
    disk = make_disk(tmp_path)

    with pytest.raises(InvalidPathError):
        await disk.put(path, b"x")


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


async def test_s3_round_trip_and_missing_objects() -> None:
    """Store, read, check and delete objects in the bucket."""
    disk, client = make_s3_disk()

    await disk.put("reports/2026.txt", "totals")

    assert client.objects == {"ignite/reports/2026.txt": b"totals"}
    assert await disk.get("reports/2026.txt") == b"totals"
    assert await disk.exists("reports/2026.txt")
    assert await disk.delete("reports/2026.txt")
    assert not await disk.exists("reports/2026.txt")
    assert not await disk.delete("reports/2026.txt")


async def test_s3_get_missing_object_raises() -> None:
    """Raise FileNotFoundError for an object that does not exist."""
    disk, _ = make_s3_disk()

    with pytest.raises(FileNotFoundError):
        await disk.get("missing.txt")


async def test_s3_passes_other_client_errors_through(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Re-raise errors that do not mean the object is missing."""
    disk, client = make_s3_disk()

    def denied(**_: object) -> None:
        raise ClientError({"Error": {"Code": "AccessDenied"}}, "HeadObject")

    monkeypatch.setattr(client, "head_object", denied)

    with pytest.raises(ClientError):
        await disk.exists("a.txt")


async def test_s3_paths_are_checked_before_the_request() -> None:
    """Refuse traversing keys without calling the bucket."""
    disk, client = make_s3_disk()

    with pytest.raises(InvalidPathError):
        await disk.put("../escape.txt", b"x")

    assert client.objects == {}


def test_s3_refuses_local_paths() -> None:
    """Refuse a local filesystem path for an object store."""
    disk, _ = make_s3_disk()

    with pytest.raises(UnsupportedDiskOperationError):
        disk.path("a.txt")


def test_s3_url_is_built_from_the_base_url() -> None:
    """Build a URL for the object key under the base URL."""
    disk, _ = make_s3_disk(base_url="https://cdn.test/")

    assert disk.url("avatars/ada one.png") == (
        "https://cdn.test/avatars/ada%20one.png"
    )


def test_s3_url_is_refused_without_a_base_url() -> None:
    """Refuse a URL when the bucket has no public address."""
    disk, _ = make_s3_disk()

    with pytest.raises(DiskUrlUnavailableError):
        disk.url("a.txt")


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


def test_storage_builds_s3_disks() -> None:
    """Build an S3 disk from its bucket settings."""
    storage = Storage(
        Config(
            {
                "filesystems": {
                    "default": "cloud",
                    "disks": {
                        "cloud": {
                            "driver": "s3",
                            "bucket": "ignite",
                            "region": "eu-west-1",
                            "key": "",
                            "secret": "",
                            "endpoint": "http://minio.test:9000",
                            "use_path_style_endpoint": "true",
                            "url": "",
                        },
                    },
                },
            },
        ),
    )

    disk = storage.disk()

    assert isinstance(disk, S3Disk)
    assert disk.bucket == "ignite"


def test_storage_rejects_unknown_disks(tmp_path: Path) -> None:
    """Refuse a disk that is not configured."""
    storage = Storage(make_config(tmp_path, private={}))

    with pytest.raises(InvalidConfigError):
        storage.disk("elsewhere")


def test_storage_rejects_unknown_drivers() -> None:
    """Refuse a disk that uses a driver other than local or s3."""
    storage = Storage(
        Config(
            {
                "filesystems": {
                    "default": "cloud",
                    "disks": {"cloud": {"driver": "ftp", "root": "x"}},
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
