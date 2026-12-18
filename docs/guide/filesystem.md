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

await storage.disk().put("reports/2026.txt", "Quarterly totals")
await storage.disk("public").put("avatars/ada.png", avatar_bytes)

data = await storage.disk().get("reports/2026.txt")
storage.disk("public").url("avatars/ada.png")
```

`put`, `get`, `exists` and `delete` are async, so the event loop is never blocked.
`path` and `url` are synchronous.

| Method | Returns | Notes |
| --- | --- | --- |
| `await put(path, contents)` | none | Creates folders; text is stored as UTF-8 |
| `await get(path)` | bytes | Raises `FileNotFoundError` when missing |
| `await exists(path)` | bool | |
| `await delete(path)` | bool | `False` when there was no file |
| `path(path)` | absolute `Path` | Local disks only; raises `UnsupportedDiskOperationError` on S3 |
| `url(path)` | string | Raises `DiskUrlUnavailableError` when the disk has no URL |

## Drivers

| Driver | Settings |
| --- | --- |
| `local` | `root`, `url` |
| `s3` | `bucket`, `region`, `key`, `secret`, `endpoint`, `use_path_style_endpoint`, `url` |

Empty S3 credentials use the AWS default credential chain, the same as the AWS CLI.
Set `endpoint` and `use_path_style_endpoint=true` for MinIO or other S3-compatible
stores.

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

The public disk is not yet linked into a `public/` folder, because the backend
does not serve static files. Other cloud drivers would be added as another
driver in `app/filesystem/`.
