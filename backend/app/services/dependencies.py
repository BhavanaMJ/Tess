"""Shared FastAPI service dependency providers.

Keeps API routers decoupled from one another while preserving a single
canonical function object for FastAPI `app.dependency_overrides` in tests.
"""

from typing import Any
from fastapi import Depends
from supabase import Client

from app.core.auth import get_current_user, get_supabase_client, get_user_id
from app.services.productivity.service import ProductivityService
from app.services.future.service import FutureService
from app.services.companion.service import CompanionService


def get_prod_service(
    user: Any = Depends(get_current_user),
    supabase: Client = Depends(get_supabase_client),
) -> ProductivityService:
    return ProductivityService(supabase=supabase, user_id=get_user_id(user))


def get_future_service(
    user: Any = Depends(get_current_user),
    supabase: Client = Depends(get_supabase_client),
) -> FutureService:
    return FutureService(supabase=supabase, user_id=get_user_id(user))


def get_companion_service(
    user: Any = Depends(get_current_user),
    supabase: Client = Depends(get_supabase_client),
) -> CompanionService:
    return CompanionService(supabase=supabase, user_id=get_user_id(user))

