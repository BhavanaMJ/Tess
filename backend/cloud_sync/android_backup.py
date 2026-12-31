"""Independent encrypted backup of debug standalone Android SQLite databases.

Use only with your own USB-debug-enabled phone and apps closed/stopped.
No force-stop, install, uninstall, cloud calls, or phone writes. Media files
and Android auth sessions are intentionally excluded. For recovery, extract
to a new laptop directory, inspect, and import only through verified app tools.
"""
import argparse
from contextlib import closing
import getpass
import io
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import zipfile

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

APPS = {"piggy": "piggy_local.db", "attire": "attire_local.db", "orna": "orna_local.db"}
PREFIX = "ai.tess.companion.flutter."
MAGIC = b"TESSANDROIDDB1\n"
LIMIT = 128 * 1024 * 1024


def adb(serial, *args, allow_failure=False):
    result = subprocess.run(["adb", "-s", serial, *args],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90)
    if result.returncode and not allow_failure:
        raise RuntimeError("ADB request failed; check authorization, debug app and device.")
    return result


def read_profile(serial, name):
    package = PREFIX + name
    # Refuse if a process is running. Users must keep all apps closed until done.
    def require_stopped():
        result = adb(serial, "shell", "pidof", package, allow_failure=True)
        if result.returncode not in (0, 1) or result.stdout.strip() or result.stderr.strip():
            raise RuntimeError("Keep the target app force-stopped during backup.")
    def read_file(path, optional=False):
        if optional:
            # distinguish missing sidecar from a denied run-as/read operation
            exists = adb(serial, "shell", "run-as", package, "ls", "-l", path, allow_failure=True)
            if exists.returncode:
                msg = (exists.stderr + exists.stdout).lower()
                if b"no such file or directory" in msg:
                    return None
                raise RuntimeError("Could not check SQLite sidecar.")
        data = adb(serial, "exec-out", "run-as", package, "cat", path).stdout
        if len(data) > LIMIT:
            raise ValueError("Database file exceeds safe limit.")
        return data
    require_stopped()
    path = "app_flutter/" + APPS[name]
    def read_set():
        return {suffix: read_file(path+suffix, optional=bool(suffix))
                for suffix in ("", "-wal", "-journal")}
    first = read_set()
    second = read_set()
    require_stopped()
    if first != second:
        raise RuntimeError("SQLite files changed during backup; try again after stopping the app.")
    if not first[""]:
        raise RuntimeError("Empty database backup.")
    return first


def consolidate(files):
    """Recover WAL/rollback journal into an isolated SQLite copy, then verify."""
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for suffix, contents in files.items():
            if suffix not in ("", "-wal", "-journal"):
                raise ValueError("Invalid backup file.")
            if contents is not None:
                (root / ("source.db" + suffix)).write_bytes(contents)
        with closing(sqlite3.connect(root / "source.db")) as source, closing(sqlite3.connect(root / "clean.db")) as dest:
            if source.execute("pragma integrity_check").fetchall() != [("ok",)]:
                raise ValueError("Source database integrity check failed.")
            source.backup(dest)
            if dest.execute("pragma integrity_check").fetchall() != [("ok",)]:
                raise ValueError("Recovered database integrity check failed.")
        return (root / "clean.db").read_bytes()


def seal(databases, password):
    if set(databases) != set(APPS):
        raise ValueError("All three module databases are required.")
    if sum(map(len, databases.values())) > LIMIT:
        raise ValueError("Backup exceeds safe aggregate size.")
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as out:
        for name, data in databases.items():
            out.writestr(APPS[name], data)
    salt, nonce = os.urandom(16), os.urandom(12)
    key = Scrypt(salt=salt, length=32, n=2**17, r=8, p=1).derive(password.encode())
    return MAGIC + salt + nonce + AESGCM(key).encrypt(nonce, stream.getvalue(), MAGIC)


def unseal(envelope, password):
    if not envelope.startswith(MAGIC) or len(envelope) > LIMIT+1024*1024 or len(envelope) < len(MAGIC)+44:
        raise ValueError("Invalid archive.")
    data = envelope[len(MAGIC):]
    salt, nonce, cipher = data[:16], data[16:28], data[28:]
    key = Scrypt(salt=salt, length=32, n=2**17, r=8, p=1).derive(password.encode())
    zipdata = AESGCM(key).decrypt(nonce, cipher, MAGIC)
    with zipfile.ZipFile(io.BytesIO(zipdata)) as archive:
        if sorted(archive.namelist()) != sorted(APPS.values()) or sum(
                f.file_size for f in archive.infolist()) > LIMIT:
            raise ValueError("Invalid archive contents.")
        return {name: archive.read(path) for name, path in APPS.items()}


def write_private(path, data):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("create", "verify", "recover-offline"))
    parser.add_argument("archive", type=Path)
    parser.add_argument("--serial")
    parser.add_argument("--apps-stopped", action="store_true")
    parser.add_argument("--destination", type=Path)
    parser.add_argument("--password-stdin", action="store_true",
                        help="Read an explicitly configured OS-keyring secret from stdin.")
    args = parser.parse_args()
    password = sys.stdin.readline(4097).rstrip("\r\n") if args.password_stdin else getpass.getpass("Backup passphrase: ")
    if not password or len(password) > 4096:
        parser.error("Valid backup passphrase required.")
    if args.action == "create":
        if not args.serial or not args.apps_stopped or args.archive.exists():
            parser.error("Use --serial and --apps-stopped, and choose a new archive.")
        if len(password) < 12 or (not args.password_stdin and getpass.getpass("Confirm passphrase: ") != password):
            parser.error("Use a matching passphrase of at least 12 characters.")
        databases = {name: consolidate(read_profile(args.serial, name)) for name in APPS}
        archive = seal(databases, password)
        if unseal(archive, password) != databases:
            raise ValueError("Backup verification failed.")
        write_private(args.archive, archive)
        print("Verified encrypted SQLite backup of all three apps.")
    else:
        if args.archive.stat().st_size > LIMIT + 1024*1024:
            raise ValueError("Archive exceeds safety limit.")
        databases = unseal(args.archive.read_bytes(), password)
        for data in databases.values():
            consolidate({"": data})
        if args.action == "recover-offline":
            if args.destination is None:
                parser.error("Provide a new --destination directory.")
            args.destination.mkdir(mode=0o700)
            for name, data in databases.items():
                write_private(args.destination / APPS[name], data)
            print("Recovered three verified SQLite files. No phone changes.")
        else:
            print("Verified all three database files.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        raise SystemExit(f"Android backup failed ({type(exc).__name__}); no success reported.") from None
