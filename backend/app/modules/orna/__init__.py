"""Orna Personal Jewellery domain module."""

from app.platform.module_registry import ModuleDescriptor
from .api.router import router
from .config import orna_settings

module_descriptor = ModuleDescriptor(
    name="orna",
    prefix="/api/v1/orna",
    router=router,
    enabled=orna_settings.enabled,
    description="Orna Personal Jewellery Organizer module",
)

