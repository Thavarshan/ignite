# Filesystem

The backend reads and writes files through named disks, like Laravel's
`Storage` facade. Disks are configured in `backend/src/ignite/config/filesystems.yaml`.

| Disk | Root | Public URL | Use |
| --- | --- | --- | --- |
| `local` | `storage/app/private` | none | Private files, never served directly |
| `public` | `storage/app/public` | `APP_URL/storage` | Files that may be served publicly |

The default disk is `local`. Set `FILESYSTEM_DISK` to change it.

## Using a disk

Inject the `Storage` manager and pick a disk:

```python
storage: FromDishka[Storage]

storage.disk().put("reports/2026.txt", "Quarterly totals")
storage.disk("public").put("avatars/ada.png", avatar_bytes)

data = storage.disk().get("reports/2026.txt")
storage.disk("public").url("avatars/ada.png")
```

| Method | Returns | Notes |
| --- | --- | --- |
| `put(path, contents)` | none | Creates folders; text is stored as UTF-8 |
| `get(path)` | bytes | Raises `FileNotFoundError` when missing |
| `exists(path)` | bool | |
| `delete(path)` | bool | `False` when there was no file |
| `path(path)` | absolute `Path` | |
| `url(path)` | string | Raises `DiskUrlUnavailableError` on a private disk |

## Paths

Paths are relative to the disk's root. Empty paths, absolute paths and paths
that leave the root with `..` raise `InvalidPathError`.

## Layout

```text
backend/
├── src/ignite/config/filesystems.yaml   disks
├── src/ignite/app/contracts/filesystem.py   the Disk contract
├── src/ignite/app/filesystem/           Storage manager and local driver
└── storage/app/
    ├── private/                         local disk
    └── public/                          public disk
```

The `storage/app` folders are ignored by git, except their `.gitignore` files.

## Current limits

Only the `local` driver exists. Cloud drivers such as S3 would be added as
another driver in `app/filesystem/`. The public disk is not yet linked into a
`public/` folder, because the backend does not serve static files.
