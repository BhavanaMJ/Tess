"""Stateless TESS sync transport (not the full domain API).

Forwards the caller's authenticated Supabase JWT to the two versioned RPCs.
No service-role key, server-side mutable files, or unauthenticated write path.
"""
import os
import json
from typing import Literal
from uuid import UUID

import httpx
from fastapi import FastAPI, HTTPException, Request, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ValidationError
from urllib.parse import urlparse

Module = Literal["piggy", "attire", "orna"]
MAX_BODY = 96 * 1024
app = FastAPI(title="TESS cloud sync", version="1.0.0", docs_url=None, redoc_url=None, openapi_url=None)


class Change(BaseModel):
    collection: str = Field(pattern=r"^[a-z][a-z0-9_]{0,63}$")
    record_id: str = Field(min_length=1,max_length=160)
    operation_id: UUID
    expected_revision: int = Field(ge=0,le=9223372036854775807)
    payload: dict = Field(default_factory=dict)
    deleted: bool = False


def configuration():
    url = os.getenv("SUPABASE_URL", "").rstrip("/")
    key = os.getenv("SUPABASE_PUBLISHABLE_KEY", "")
    parts = urlparse(url)
    if parts.scheme != "https" or not parts.hostname or not parts.hostname.endswith(".supabase.co") or parts.path or parts.query or parts.fragment or parts.username or parts.password or not key.startswith("sb_publishable_"):
        raise HTTPException(503, "Sync configuration unavailable")
    return url, key


def bearer(request: Request) -> str:
    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer ") or len(auth) > 8192 or len(auth.split(".")) != 3:
        raise HTTPException(401, "Supabase user access token required")
    return auth


async def rpc(request: Request, name: str, payload: dict):
    auth = bearer(request)
    url, key = configuration()
    try:
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=False) as client:
            result = await client.post(
                f"{url}/rest/v1/rpc/{name}",
                headers={"apikey": key, "Authorization": auth},
                json=payload,
            )
    except httpx.HTTPError:
        raise HTTPException(503, "Cloud sync temporarily unavailable") from None
    if result.status_code in (401,403):
        raise HTTPException(result.status_code, "Sync access denied")
    if result.status_code == 400:
        raise HTTPException(400, "Invalid sync request")
    if result.status_code == 429:
        raise HTTPException(429, "Cloud sync temporarily rate limited")
    if not result.is_success:
        raise HTTPException(503, "Cloud sync temporarily unavailable")
    try:
        body = result.json()
        if not isinstance(body,dict):
            raise ValueError()
    except ValueError:
        raise HTTPException(502, "Unexpected cloud response") from None
    return body


@app.get("/health")
async def health():
    configuration()
    return {"status":"ok","service":"tess-sync","protocol":1,"scope":"sync-only"}


@app.post("/api/v1/sync/{module}/push")
async def push(module: Module, request: Request):
    bearer(request)
    chunks = bytearray()
    async for chunk in request.stream():
        if len(chunks) + len(chunk) > MAX_BODY:
            raise HTTPException(413,"Sync request too large")
        chunks.extend(chunk)
    try:
        change = Change.model_validate_json(bytes(chunks))
        if len(json.dumps(change.payload,ensure_ascii=False,allow_nan=False).encode()) > 65536 or (change.deleted and change.payload):
            raise ValueError()
    except (ValidationError,ValueError):
        raise HTTPException(422,"Invalid sync change") from None
    body = await rpc(request,"tess_sync_push_v1",{
        "p_module":module,"p_collection":change.collection,"p_record_id":change.record_id,
        "p_operation_id":str(change.operation_id),"p_expected_revision":change.expected_revision,
        "p_payload":change.payload,"p_deleted":change.deleted,
    })
    if body.get("status") not in ("accepted","conflict"):
        raise HTTPException(502,"Unexpected cloud response")
    return JSONResponse(body,status_code=409 if body["status"]=="conflict" else 200)


@app.get("/api/v1/sync/{module}/pull")
async def pull(module: Module,request: Request,
               after: int = Query(0,ge=0,le=9223372036854775807),
               limit: int = Query(100,ge=1,le=200)):
    return await rpc(request,"tess_sync_pull_v1",{
        "p_module":module,"p_after":after,"p_limit":limit,
    })
