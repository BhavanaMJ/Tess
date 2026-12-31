"""Independent, encrypted export of TESS cloud sync records and private media.

Run on a trusted computer, not Render. No password/token is stored. Quiesce
all sync writers before export; this is not a full Supabase project dump.
"""
import argparse
import base64
from datetime import datetime, timezone
import getpass
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.parse import quote, urlparse
from uuid import UUID

import httpx
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt

MODULES = ("piggy", "attire", "orna")
BUCKET = "tess-private-media"
MAGIC = b"TESSBACKUP1\n"
MAX_ARCHIVE = 128 * 1024 * 1024
MAX_PHOTO = 5 * 1024 * 1024


def encode_export(data, password):
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    if len(body) > MAX_ARCHIVE:
        raise ValueError("Export exceeds safe memory limit; use a streaming backup.")
    salt, nonce = os.urandom(16), os.urandom(12)
    key = Scrypt(salt=salt, length=32, n=2**17, r=8, p=1).derive(password.encode())
    return MAGIC + salt + nonce + AESGCM(key).encrypt(nonce, body, MAGIC)


def decode_export(data, password):
    if not data.startswith(MAGIC) or len(data) > MAX_ARCHIVE + 64 or len(data) < len(MAGIC) + 44:
        raise ValueError("Invalid backup envelope.")
    data = data[len(MAGIC):]
    salt, nonce, encoded = data[:16], data[16:28], data[28:]
    key = Scrypt(salt=salt, length=32, n=2**17, r=8, p=1).derive(password.encode())
    obj = json.loads(AESGCM(key).decrypt(nonce, encoded, MAGIC))
    if obj.get("format") != "tess-cloud-sync-v1" or set(obj["records"]) != set(MODULES):
        raise ValueError("Unknown backup format.")
    for item in obj["media"]:
        binary = base64.b64decode(item["base64"], validate=True)
        if hashlib.sha256(binary).hexdigest() != item["sha256"]:
            raise ValueError("Media checksum mismatch.")
    return obj


def checked(response):
    if not response.is_success:
        raise RuntimeError(f"Cloud export request failed (HTTP {response.status_code}).")
    return response


def export_cloud(client):
    uid = str(UUID(checked(client.get("/auth/v1/user")).json()["id"]))
    result = {"format":"tess-cloud-sync-v1", "created_at":datetime.now(timezone.utc).isoformat(),
              "owner_id":uid, "records":{}, "media":[]}
    used = 0
    for module in MODULES:
        records, after = [], 0
        while True:
            page = checked(client.post("/rest/v1/rpc/tess_sync_pull_v1",
                json={"p_module":module,"p_after":after,"p_limit":100})).json()
            batch = page["records"]
            if not batch:
                break
            cursor = page["next_cursor"]
            if not isinstance(cursor,int) or cursor <= after:
                raise ValueError("Invalid sync pagination.")
            used += len(json.dumps(batch, ensure_ascii=False).encode())
            if used > MAX_ARCHIVE:
                raise ValueError("Record export exceeds safe memory limit.")
            records.extend(batch)
            after = cursor
        result["records"][module] = records
        prefix = f"{uid}/{module}"
        offset = 0
        while True:
            items = checked(client.post(f"/storage/v1/object/list/{BUCKET}",json={
                "prefix":prefix,"limit":100,"offset":offset,
                "sortBy":{"column":"name","order":"asc"}})).json()
            if not items:
                break
            for item in items:
                name = item["name"]
                if not name or "/" in name or "\\" in name or name in (".","..") or not item.get("id"):
                    raise ValueError("Unexpected media path; inspect storage before backing up.")
                path = f"{prefix}/{name}"
                binary = bytearray()
                with client.stream("GET",f"/storage/v1/object/authenticated/{BUCKET}/{quote(path,safe='/')}") as response:
                    checked(response)
                    for chunk in response.iter_bytes():
                        binary.extend(chunk)
                        if len(binary)>MAX_PHOTO:
                            raise ValueError("Media exceeds configured file limit.")
                used += (len(binary)*4//3)+1024
                if used>MAX_ARCHIVE:
                    raise ValueError("Media export exceeds safe memory limit.")
                result["media"].append({"path":path,"sha256":hashlib.sha256(binary).hexdigest(),
                    "base64":base64.b64encode(binary).decode()})
            offset += len(items)
    return result


def recover_offline(data, destination):
    """Recover verified records and media into a NEW private directory.

    No database mutation, account switch, remote upload, or overwrite.
    The returned directory contains sensitive plaintext; keep it private.
    """
    destination = Path(destination)
    uid = str(UUID(data["owner_id"]))
    checked_media = []
    seen = set()
    for item in data["media"]:
        parts = item["path"].split("/")
        if (len(parts) != 3 or parts[0] != uid or parts[1] not in MODULES
                or not parts[2] or parts[2] in (".", "..")
                or "\\" in parts[2] or any(ord(c) < 32 for c in parts[2])
                or item["path"] in seen):
            raise ValueError("Unsafe or duplicate recovery media path.")
        seen.add(item["path"])
        binary = base64.b64decode(item["base64"], validate=True)
        if len(binary) > MAX_PHOTO or hashlib.sha256(binary).hexdigest() != item["sha256"]:
            raise ValueError("Invalid recoverable photo.")
        checked_media.append((parts[1], parts[2], binary))
    # The destination must not exist; no preexisting symlinks can be traversed.
    destination.mkdir(mode=0o700)
    def write_new(path, contents):
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(fd, "wb") as output:
            output.write(contents)
            output.flush()
            os.fsync(output.fileno())
    for module in MODULES:
        folder = destination / module
        folder.mkdir(mode=0o700)
        (folder / "media").mkdir(mode=0o700)
        write_new(folder / "records.json", json.dumps(data["records"][module],
            ensure_ascii=False, indent=2, allow_nan=False).encode())
    for module, name, binary in checked_media:
        write_new(destination / module / "media" / name, binary)
    write_new(destination / "manifest.json", json.dumps({
        "format": data["format"], "owner_id": uid, "created_at": data["created_at"],
        "record_counts": {module: len(data["records"][module]) for module in MODULES},
        "media_count": len(checked_media),
    }, indent=2).encode())
    return destination


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["create","verify","recover-offline"])
    p.add_argument("archive",type=Path)
    p.add_argument("--writers-stopped",action="store_true")
    p.add_argument("--destination", type=Path)
    args = p.parse_args()
    password = getpass.getpass("Backup passphrase: ")
    if not password:
        p.error("Passphrase required.")
    if args.action in ("verify", "recover-offline"):
        if args.archive.stat().st_size>MAX_ARCHIVE+64:
            p.error("Archive exceeds safe memory limit.")
        data = decode_export(args.archive.read_bytes(),password)
        if args.action == "recover-offline":
            if args.destination is None:
                p.error("Provide a new private --destination directory.")
            recover_offline(data, args.destination)
            print("Recovered verified records and media to a new private directory. No cloud changes.")
        else:
            print("Verified:",sum(map(len,data["records"].values())),"records,",len(data["media"]),"media files")
        return
    if not args.writers_stopped:
        p.error("Stop all sync writers and pass --writers-stopped.")
    if len(password)<12 or getpass.getpass("Confirm passphrase: ")!=password:
        p.error("Use a matching passphrase of at least 12 characters.")
    url = os.environ.get("SUPABASE_URL","").rstrip("/")
    key = os.environ.get("SUPABASE_PUBLISHABLE_KEY","")
    parsed = urlparse(url)
    if parsed.scheme!="https" or not re.fullmatch(r"[a-z0-9]+\.supabase\.co",parsed.netloc) or parsed.path or parsed.query or parsed.fragment or not key.startswith("sb_publishable_"):
        p.error("Set approved Supabase URL and publishable key in your environment.")
    if args.archive.exists():
        p.error("Archive already exists; choose a new filename.")
    token = getpass.getpass("Supabase user access token (not service key): ")
    if not token or token.count(".")!=2:
        p.error("A user JWT is required.")
    with httpx.Client(base_url=url,headers={"apikey":key,"Authorization":f"Bearer {token}"},timeout=30,follow_redirects=False) as client:
        data = export_cloud(client)
    envelope = encode_export(data,password)
    decode_export(envelope,password)
    fd = os.open(args.archive,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"wb") as f:
        f.write(envelope)
        f.flush()
        os.fsync(f.fileno())
    print("Encrypted and verified export:",args.archive)


if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        # Avoid dumping request headers, credentials, response bodies or records.
        raise SystemExit(f"Backup failed ({type(exc).__name__}). No successful backup was reported.") from None
