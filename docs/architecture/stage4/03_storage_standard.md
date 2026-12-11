# 03 — Storage Standard

## Interface & Local-First Default
`BaseStorageBackend` (`backend/app/platform/storage.py`) defines `save`, `retrieve`, `delete`, `exists`, and `get_metadata`, returning `StoredFileMetadata` (`key`, `namespace`, `user_id`, `filename`, `content_type`, `size_bytes`, `sha256`, `created_at`).

`LocalDiskStorage` is the default zero-cost implementation storing files under `backend/app/media/platform/<namespace>/<user_id>/`. Existing Wardrobe `MEDIA_ROOT` files remain untouched.

## Security & Validation Controls
- **User & Namespace Isolation:** Every key is scoped to `(namespace, user_id)` and validated against `^[A-Za-z0-9._-]+$`.
- **Path Traversal Prevention:** `os.path.realpath()` verifies all resolved paths remain strictly inside `<root>/<namespace>/<user_id>/`, raising `StorageSecurityError` otherwise.
- **Input Validation:** Rejects empty files, oversized payloads (`max_bytes`, default 25 MB), hidden/dot filenames, and disallowed extensions (`StorageValidationError`).

## Future Cloud Adapter
Implement `BaseStorageBackend` (e.g., `SupabaseStorageBackend` or `S3StorageBackend`) without changing any calling module's service code.

