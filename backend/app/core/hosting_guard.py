"""Fail closed on ephemeral Render hosting until cloud persistence exists."""

import os
from collections.abc import Mapping


def require_supported_hosting(env: Mapping[str, str] | None = None) -> None:
    """Protect the current SQLite and filesystem-backed server from data loss.

    Render exposes RENDER=true. No override is allowed while the application's
    writable repositories and photo stores still depend on persistent local disk.
    The guard must be replaced by real durable-adapter checks once migrated.
    """
    values = os.environ if env is None else env
    if values.get("RENDER", "").strip().lower() == "true":
        raise RuntimeError(
            "TESS cannot start on Render: server-side SQLite and media still "
            "require persistent storage. Complete and verify PostgreSQL and "
            "private object-storage adapters before enabling Render hosting."
        )
