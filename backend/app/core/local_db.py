"""Temporary backward-compatibility re-export shim.

LocalWardrobeDB has been relocated to app.services.wardrobe.local_db
to enforce modular domain ownership (ADR-002).
"""

from app.services.wardrobe.local_db import LocalWardrobeDB, DB_DIR, DB_PATH

__all__ = ["LocalWardrobeDB", "DB_DIR", "DB_PATH"]
