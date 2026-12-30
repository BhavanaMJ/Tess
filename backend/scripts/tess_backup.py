"""Maintenance-mode backup of TESS server data. Never overwrite a live database.

Run with API and any other data writers stopped. Archives are sensitive: store
on an encrypted private volume. This does not export Supabase-hosted tables or
device-local SQLite data.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import zipfile

DATA_ROOTS = ("data", "app/data", "app/media")


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def backup(root: Path, output: Path) -> None:
    root, output = root.resolve(), output.resolve()
    if output.exists():
        raise FileExistsError(output)
    for rel in DATA_ROOTS:
        if output.is_relative_to(root / rel):
            raise ValueError("Store the archive outside the data directories")
    output.parent.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, str] = {}
    fd, name = tempfile.mkstemp(prefix=".tess-backup-", dir=output.parent)
    os.close(fd)
    tmp = Path(name)
    try:
        with zipfile.ZipFile(tmp, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for rel in DATA_ROOTS:
                base = root / rel
                if not base.exists():
                    continue
                if base.is_symlink() or base.resolve() != base:
                    raise ValueError(f"Refusing linked data directory: {rel}")
                for file in sorted(base.rglob("*")):
                    if file.is_symlink() or file.resolve() != file:
                        raise ValueError("Refusing symlink in data tree")
                    if not file.is_file() or file.name.endswith(("-wal", "-shm", "-journal")):
                        continue
                    if file.name.startswith(".env"):
                        continue
                    if file.suffix.lower() in (".sqlite", ".sqlite3", ".db"):
                        with tempfile.TemporaryDirectory() as scratch:
                            copy = Path(scratch) / "copy.sqlite3"
                            with sqlite3.connect(file.as_uri() + "?mode=ro", uri=True) as src, sqlite3.connect(copy) as dst:
                                src.backup(dst)
                                if dst.execute("PRAGMA integrity_check").fetchone() != ("ok",):
                                    raise ValueError("SQLite integrity check failed")
                            data = copy.read_bytes()
                    else:
                        data = file.read_bytes()
                    key = file.relative_to(root).as_posix()
                    manifest[key] = digest(data)
                    archive.writestr(key, data)
            if not manifest:
                raise ValueError("No data files found; refusing an empty backup")
            archive.writestr("manifest.json", json.dumps({"version": 1, "sha256": manifest}, sort_keys=True))
        verify(tmp)
        # Atomic publication without replacing an existing backup.
        os.link(tmp, output)
    finally:
        tmp.unlink(missing_ok=True)


def verify(path: Path) -> None:
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise ValueError("Duplicate archive entries")
        manifest = json.loads(archive.read("manifest.json"))
        entries = manifest["sha256"]
        if manifest["version"] != 1 or not entries or set(names) != set(entries) | {"manifest.json"}:
            raise ValueError("Invalid backup manifest")
        for name, expected in entries.items():
            parts = Path(name).parts
            if ".." in parts or Path(name).is_absolute() or not any(name.startswith(rel + "/") for rel in DATA_ROOTS):
                raise ValueError("Unsafe archive entry")
            if digest(archive.read(name)) != expected:
                raise ValueError(f"Checksum mismatch: {name}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="operation", required=True)
    create = sub.add_parser("create")
    create.add_argument("--root", type=Path, default=Path.cwd())
    create.add_argument("--output", type=Path, required=True)
    create.add_argument("--writers-stopped", action="store_true", required=True)
    check = sub.add_parser("verify")
    check.add_argument("archive", type=Path)
    args = parser.parse_args()
    if args.operation == "create":
        backup(args.root, args.output)
    else:
        verify(args.archive)
    print("Backup checksum verification passed")


if __name__ == "__main__":
    main()
