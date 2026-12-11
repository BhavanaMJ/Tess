"""Piggy Personal Finance domain module."""

from app.platform.module_registry import ModuleDescriptor
from .api.router import router
from .config import piggy_settings

module_descriptor = ModuleDescriptor(
    name="piggy",
    prefix="/api/v1/piggy",
    router=router,
    enabled=piggy_settings.enabled,
    description="Piggy Personal Finance module",
)

