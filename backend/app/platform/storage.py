"""Reusable Storage Abstraction for TESS.

Provides a local-first filesystem implementation (`LocalDiskStorage`) and a
provider-agnostic interface (`BaseStorageBackend`) for future cloud adapters
without modifying existing Wardrobe MEDIA_ROOT files.
"""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
import hashlib
import os
import re
from typing import Optional, Set
from pydantic import BaseModel

DEFAULT_STORAGE_ROOT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "media",
    "platform",
)

_SAFE_SEGMENT_RE = re.compile(r"^[A-Za-z0-9._-]+$")


class StorageError(RuntimeError):
    """Base exception for platform storage operations."""


class StorageValidationError(StorageError):
    """Raised when uploaded file content, size, or extension fails validation."""


class StorageSecurityError(StorageError):
    """Raised on path traversal or unauthorized namespace/user access."""


class StorageNotFoundError(StorageError):
    """Raised when a requested file does not exist."""


class StoredFileMetadata(BaseModel):
    key: str
    namespace: str
    user_id: str
    filename: str
    content_type: str = "application/octet-stream"
    size_bytes: int
    sha256: str
    created_at: str


class BaseStorageBackend(ABC):
    """Adapter interface for local and future cloud storage backends."""

    @abstractmethod
    def save(
        self,
        namespace: str,
        user_id: str,
        filename: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> StoredFileMetadata:
        pass

    @abstractmethod
    def retrieve(self, namespace: str, user_id: str, key: str) -> bytes:
        pass

    @abstractmethod
    def delete(self, namespace: str, user_id: str, key: str) -> bool:
        pass

    @abstractmethod
    def exists(self, namespace: str, user_id: str, key: str) -> bool:
        pass

    @abstractmethod
    def get_metadata(self, namespace: str, user_id: str, key: str) -> StoredFileMetadata:
        pass


class LocalDiskStorage(BaseStorageBackend):
    """Local-first filesystem storage with strict user & path-traversal isolation."""

    def __init__(
        self,
        root_dir: str = DEFAULT_STORAGE_ROOT,
        max_bytes: int = 25 * 1024 * 1024,
        allowed_extensions: Optional[Set[str]] = None,
    ) -> None:
        self.root_dir = os.path.realpath(root_dir)
        self.max_bytes = max_bytes
        self.allowed_extensions = allowed_extensions
        os.makedirs(self.root_dir, exist_ok=True)

    def _validate_segment(self, value: str, label: str) -> str:
        if not value or ".." in value or "/" in value or "\\" in value or not _SAFE_SEGMENT_RE.match(value):
            raise StorageSecurityError(f"Unsafe {label}: {value!r}")
        return value

    def _sanitize_filename(self, filename: str) -> str:
        base = os.path.basename(filename or "").strip()
        cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)
        if not cleaned or cleaned in (".", "..") or cleaned.startswith("."):
            raise StorageValidationError(f"Invalid filename: {filename!r}")
        if self.allowed_extensions is not None:
            _, ext = os.path.splitext(cleaned.lower())
            if ext not in self.allowed_extensions:
                raise StorageValidationError(f"Unsupported file extension: {ext or '<none>'}")
        return cleaned

    def _resolve_user_path(self, namespace: str, user_id: str, key: str) -> str:
        ns = self._validate_segment(namespace, "namespace")
        uid = self._validate_segment(user_id, "user_id")
        safe_key = self._validate_segment(key, "key")
        user_root = os.path.realpath(os.path.join(self.root_dir, ns, uid))
        target = os.path.realpath(os.path.join(user_root, safe_key))
        if not target.startswith(user_root + os.sep):
            raise StorageSecurityError("Path traversal detected.")
        return target

    def save(
        self,
        namespace: str,
        user_id: str,
        filename: str,
        data: bytes,
        content_type: str = "application/octet-stream",
    ) -> StoredFileMetadata:
        if not data:
            raise StorageValidationError("Cannot store empty file.")
        if len(data) > self.max_bytes:
            raise StorageValidationError(f"File exceeds maximum size of {self.max_bytes} bytes.")

        safe_name = self._sanitize_filename(filename)
        digest = hashlib.sha256(data).hexdigest()
        key = f"{digest[:12]}_{safe_name}"
        target = self._resolve_user_path(namespace, user_id, key)
        os.makedirs(os.path.dirname(target), exist_ok=True)

        with open(target, "wb") as f:
            f.write(data)

        return StoredFileMetadata(
            key=key,
            namespace=namespace,
            user_id=user_id,
            filename=safe_name,
            content_type=content_type,
            size_bytes=len(data),
            sha256=digest,
            created_at=datetime.now(timezone.utc).isoformat(),
        )

    def retrieve(self, namespace: str, user_id: str, key: str) -> bytes:
        target = self._resolve_user_path(namespace, user_id, key)
        if not os.path.exists(target):
            raise StorageNotFoundError(f"Stored file '{key}' not found.")
        with open(target, "rb") as f:
            return f.read()

    def delete(self, namespace: str, user_id: str, key: str) -> bool:
        target = self._resolve_user_path(namespace, user_id, key)
        if not os.path.exists(target):
            return False
        os.remove(target)
        return True

    def exists(self, namespace: str, user_id: str, key: str) -> bool:
        target = self._resolve_user_path(namespace, user_id, key)
        return os.path.isfile(target)

    def get_metadata(self, namespace: str, user_id: str, key: str) -> StoredFileMetadata:
        data = self.retrieve(namespace, user_id, key)
        target = self._resolve_user_path(namespace, user_id, key)
        stat = os.stat(target)
        return StoredFileMetadata(
            key=key,
            namespace=namespace,
            user_id=user_id,
            filename=key.split("_", 1)[1] if "_" in key else key,
            size_bytes=stat.st_size,
            sha256=hashlib.sha256(data).hexdigest(),
            created_at=datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc).isoformat(),
        )


def get_storage_backend(
    root_dir: str = DEFAULT_STORAGE_ROOT,
    allowed_extensions: Optional[Set[str]] = None,
) -> BaseStorageBackend:
    return LocalDiskStorage(root_dir=root_dir, allowed_extensions=allowed_extensions)

