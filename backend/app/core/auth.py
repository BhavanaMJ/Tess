import os
from collections import namedtuple
from typing import Any, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from supabase import create_client, Client
from app.core.config import settings

security = HTTPBearer()
_DevUser = namedtuple("User", ["id", "email"])

_DEV_STATIC_TOKENS = ("dev-token", "mock-token", "mock_jwt_token", "mock_jwt_token_bhavanamj")


def _resolve_dev_user(token: str) -> Optional[Any]:
    """Resolves local development/test tokens without calling Supabase."""
    # Never accept synthetic identities in a hosted deployment. Local testing
    # must explicitly opt in; this does not alter real Supabase JWT validation.
    if os.environ.get("TESS_ALLOW_DEV_TOKENS") != "1":
        return None
    if token in _DEV_STATIC_TOKENS or token.startswith("dev_") or token.startswith("dev-"):
        uid = "d6dd3895-95c9-414b-8f08-863ba3985492" if token == "dev-token" else f"user-{token}"
        return _DevUser(id=uid, email=f"{token}@tess.local")
    return None


def get_user_id(user: Any) -> str:
    """Robustly extracts user_id string whether user is a Supabase User object, dict, or string."""
    if hasattr(user, "id"):
        return str(user.id)
    if isinstance(user, dict) and "id" in user:
        return str(user["id"])
    return str(user)


def get_supabase_client() -> Client:
    if not settings.supabase_url or not settings.supabase_anon_key:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Supabase credentials not configured."
        )
    return create_client(settings.supabase_url, settings.supabase_anon_key)


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security), supabase: Client = Depends(get_supabase_client)):
    token = credentials.credentials
    dev_user = _resolve_dev_user(token)
    if dev_user is not None:
        return dev_user

    try:
        # Verify JWT and get user from Supabase
        user_resp = supabase.auth.get_user(token)
        if not user_resp or not user_resp.user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return user_resp.user
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Could not validate credentials: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )


def get_optional_user_id(
    authorization: Optional[str] = None,
    token: Optional[str] = None,
) -> Optional[str]:
    """Centralized optional user ID resolver for header Bearer or ?token= media access."""
    raw_token = None
    if authorization and authorization.startswith("Bearer "):
        raw_token = authorization.split("Bearer ", 1)[1].strip()
    elif token:
        raw_token = token.strip()

    if not raw_token:
        return None

    dev_user = _resolve_dev_user(raw_token)
    if dev_user is not None:
        return str(dev_user.id)

    try:
        supabase = get_supabase_client()
        user_resp = supabase.auth.get_user(raw_token)
        if user_resp and user_resp.user:
            return str(user_resp.user.id)
    except Exception:
        pass
    return None

