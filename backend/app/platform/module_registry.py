"""Lightweight Module Registration Convention for TESS Modular Monolith.

Allows domain modules to be registered with FastAPI cleanly and toggled via
configuration without embedding module business logic into `core/` or `main.py`.
"""

import logging
from typing import Dict, List, Optional
from fastapi import APIRouter, FastAPI
from pydantic import BaseModel, ConfigDict

logger = logging.getLogger(__name__)


class ModuleDescriptor(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    name: str
    prefix: str
    router: APIRouter
    version: str = "1.0.0"
    enabled: bool = True
    description: str = ""


class ModuleRegistry:
    """Tracks registered domain modules and mounts enabled routers onto FastAPI."""

    def __init__(self) -> None:
        self._modules: Dict[str, ModuleDescriptor] = {}

    def register(self, descriptor: ModuleDescriptor) -> None:
        if descriptor.name in self._modules:
            raise ValueError(f"Module '{descriptor.name}' is already registered.")
        if not descriptor.prefix.startswith("/api/v1/"):
            raise ValueError(f"Module prefix '{descriptor.prefix}' must start with '/api/v1/'.")
        self._modules[descriptor.name] = descriptor

    def get(self, name: str) -> Optional[ModuleDescriptor]:
        return self._modules.get(name)

    def list_modules(self) -> List[ModuleDescriptor]:
        return list(self._modules.values())

    def mount_all(self, app: FastAPI) -> List[str]:
        mounted: List[str] = []
        for desc in self._modules.values():
            if not desc.enabled:
                logger.info("[ModuleRegistry] Module '%s' is disabled; skipping mount.", desc.name)
                continue
            app.include_router(desc.router, prefix=desc.prefix)
            mounted.append(desc.name)
        return mounted

