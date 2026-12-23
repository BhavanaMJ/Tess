#!/usr/bin/env python3
"""Safe TESS Modular Monolith Module Scaffold Generator.

Creates a new isolated module under `backend/app/modules/<module_name>/`
following TESS Stage 4 standards without overwriting existing files or
automatically modifying `backend/app/main.py`.
"""

import argparse
from pathlib import Path
import re
import sys

MODULE_NAME_RE = re.compile(r"^[a-z][a-z0-9_]{1,30}$")
RESERVED_NAMES = {
    "core", "platform", "shared", "api", "services", "schemas", "models",
    "repositories", "tests", "main", "admin", "auth", "system", "_template",
}

DEFAULT_MODULES_ROOT = Path(__file__).resolve().parent.parent / "backend" / "app" / "modules"


def validate_module_name(name: str) -> str:
    if not MODULE_NAME_RE.match(name):
        raise ValueError(
            f"Invalid module name '{name}'. Must match ^[a-z][a-z0-9_]{{1,30}}$."
        )
    if name in RESERVED_NAMES:
        raise ValueError(f"Module name '{name}' is reserved.")
    return name


def scaffold_module(name: str, modules_root: Path = DEFAULT_MODULES_ROOT) -> Path:
    validate_module_name(name)
    module_dir = modules_root / name
    if module_dir.exists():
        raise FileExistsError(f"Target module directory already exists: {module_dir}")

    title = name.replace("_", " ").title()
    pascal = "".join(part.capitalize() for part in name.split("_"))

    dirs = [
        module_dir / "api",
        module_dir / "domain",
        module_dir / "services",
        module_dir / "repositories",
        module_dir / "schemas",
        module_dir / "tests",
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=False)

    files = {
        module_dir / "__init__.py": (
            f'"""{title} domain module."""\n\n'
            f"from app.platform.module_registry import ModuleDescriptor\n"
            f"from .api.router import router\n"
            f"from .config import {name}_settings\n\n"
            f"module_descriptor = ModuleDescriptor(\n"
            f'    name="{name}",\n'
            f'    prefix="/api/v1/{name}",\n'
            f"    router=router,\n"
            f"    enabled={name}_settings.enabled,\n"
            f'    description="{title} module",\n'
            f")\n"
        ),
        module_dir / "config.py": (
            "from pydantic_settings import BaseSettings, SettingsConfigDict\n\n\n"
            f"class {pascal}Settings(BaseSettings):\n"
            "    enabled: bool = True\n"
            f'    storage_namespace: str = "{name}"\n\n'
            f'    model_config = SettingsConfigDict(env_prefix="{name.upper()}_", extra="ignore")\n\n\n'
            f"{name}_settings = {pascal}Settings()\n"
        ),
        module_dir / "README.md": (
            f"# {title} Module\n\n"
            f"- **API Prefix:** `/api/v1/{name}`\n"
            f"- **Table Prefix:** `{name}_*`\n"
            f"- **Storage Namespace:** `{name}`\n\n"
            "## Registration (manual)\n"
            "Add to `backend/app/main.py` when ready:\n"
            "```python\n"
            f"from app.modules.{name} import module_descriptor as {name}_module\n"
            f"app.include_router({name}_module.router, prefix={name}_module.prefix)\n"
            "```\n"
        ),
        module_dir / "api" / "__init__.py": "",
        module_dir / "api" / "router.py": (
            "from typing import Any, List\n"
            "from fastapi import APIRouter, Depends\n\n"
            "from app.core.auth import get_current_user, get_user_id\n"
            f"from ..schemas.models import {pascal}ItemCreate, {pascal}ItemResponse\n"
            f"from ..services.service import {pascal}Service\n"
            f"from ..repositories.repository import InMemory{pascal}Repository\n\n"
            f'router = APIRouter(tags=["{name}"])\n'
            f"_default_repo = InMemory{pascal}Repository()\n\n\n"
            f"def get_{name}_service(user: Any = Depends(get_current_user)) -> {pascal}Service:\n"
            f"    return {pascal}Service(user_id=get_user_id(user), repository=_default_repo)\n\n\n"
            '@router.get("/health")\n'
            "def module_health() -> dict:\n"
            f'    return {{"module": "{name}", "status": "ok"}}\n\n\n'
            f'@router.post("/items", response_model={pascal}ItemResponse, status_code=201)\n'
            f"def create_item(\n"
            f"    payload: {pascal}ItemCreate,\n"
            f"    service: {pascal}Service = Depends(get_{name}_service),\n"
            f") -> {pascal}ItemResponse:\n"
            "    return service.create_item(payload)\n\n\n"
            f'@router.get("/items", response_model=List[{pascal}ItemResponse])\n'
            f"def list_items(\n"
            f"    service: {pascal}Service = Depends(get_{name}_service),\n"
            f") -> List[{pascal}ItemResponse]:\n"
            "    return service.list_items()\n"
        ),
        module_dir / "domain" / "__init__.py": "",
        module_dir / "domain" / "entities.py": (
            "from dataclasses import dataclass\n\n\n"
            "@dataclass(frozen=True)\n"
            f"class {pascal}Entity:\n"
            "    id: str\n"
            "    user_id: str\n"
            "    title: str\n"
        ),
        module_dir / "schemas" / "__init__.py": "",
        module_dir / "schemas" / "models.py": (
            "from pydantic import BaseModel, Field\n\n\n"
            f"class {pascal}ItemCreate(BaseModel):\n"
            "    title: str = Field(..., min_length=1, max_length=200)\n\n\n"
            f"class {pascal}ItemResponse(BaseModel):\n"
            "    id: str\n"
            "    user_id: str\n"
            "    title: str\n"
        ),
        module_dir / "repositories" / "__init__.py": "",
        module_dir / "repositories" / "repository.py": (
            "from abc import ABC, abstractmethod\n"
            "from collections import defaultdict\n"
            "from typing import DefaultDict, List\n"
            "import uuid\n\n"
            f"from ..domain.entities import {pascal}Entity\n\n\n"
            f"class Base{pascal}Repository(ABC):\n"
            "    @abstractmethod\n"
            f"    def create(self, user_id: str, title: str) -> {pascal}Entity:\n"
            "        pass\n\n"
            "    @abstractmethod\n"
            f"    def list_by_user(self, user_id: str) -> List[{pascal}Entity]:\n"
            "        pass\n\n\n"
            f"class InMemory{pascal}Repository(Base{pascal}Repository):\n"
            "    def __init__(self) -> None:\n"
            f"        self._items: DefaultDict[str, List[{pascal}Entity]] = defaultdict(list)\n\n"
            f"    def create(self, user_id: str, title: str) -> {pascal}Entity:\n"
            f'        entity = {pascal}Entity(id=f"{name}_{{uuid.uuid4().hex[:8]}}", user_id=user_id, title=title)\n'
            "        self._items[user_id].append(entity)\n"
            "        return entity\n\n"
            f"    def list_by_user(self, user_id: str) -> List[{pascal}Entity]:\n"
            "        return list(self._items.get(user_id, []))\n"
        ),
        module_dir / "services" / "__init__.py": "",
        module_dir / "services" / "service.py": (
            "from typing import List\n\n"
            "from app.platform.events import DomainEvent, event_bus\n"
            f"from ..repositories.repository import Base{pascal}Repository\n"
            f"from ..schemas.models import {pascal}ItemCreate, {pascal}ItemResponse\n\n\n"
            f"class {pascal}Service:\n"
            f"    def __init__(self, user_id: str, repository: Base{pascal}Repository) -> None:\n"
            "        self.user_id = user_id\n"
            "        self.repository = repository\n\n"
            f"    def create_item(self, payload: {pascal}ItemCreate) -> {pascal}ItemResponse:\n"
            "        entity = self.repository.create(user_id=self.user_id, title=payload.title)\n"
            "        event_bus.publish(\n"
            "            DomainEvent(\n"
            f'                event_name="{name}.item.created",\n'
            f'                source_module="{name}",\n'
            "                user_id=self.user_id,\n"
            '                payload={"id": entity.id},\n'
            "            )\n"
            "        )\n"
            f"        return {pascal}ItemResponse(id=entity.id, user_id=entity.user_id, title=entity.title)\n\n"
            f"    def list_items(self) -> List[{pascal}ItemResponse]:\n"
            "        return [\n"
            f"            {pascal}ItemResponse(id=e.id, user_id=e.user_id, title=e.title)\n"
            "            for e in self.repository.list_by_user(self.user_id)\n"
            "        ]\n"
        ),
        module_dir / "tests" / "__init__.py": "",
        module_dir / "tests" / f"test_{name}.py": (
            "from fastapi import FastAPI\n"
            "from fastapi.testclient import TestClient\n\n"
            f"from app.modules.{name} import module_descriptor\n\n"
            "app = FastAPI()\n"
            "app.include_router(module_descriptor.router, prefix=module_descriptor.prefix)\n"
            "client = TestClient(app)\n"
            'HEADERS = {"Authorization": "Bearer dev-token"}\n\n\n'
            f"def test_{name}_health():\n"
            f'    res = client.get("/api/v1/{name}/health")\n'
            "    assert res.status_code == 200\n"
            f'    assert res.json()["module"] == "{name}"\n\n\n'
            f"def test_{name}_item_crud_and_isolation():\n"
            f'    res = client.post("/api/v1/{name}/items", json={{"title": "Sample"}}, headers=HEADERS)\n'
            "    assert res.status_code == 201\n"
            '    assert res.json()["title"] == "Sample"\n\n'
            f'    other = client.get("/api/v1/{name}/items", headers={{"Authorization": "Bearer dev-other"}})\n'
            "    assert other.status_code == 200\n"
            "    assert other.json() == []\n"
        ),
    }

    for path, content in files.items():
        path.write_text(content, encoding="utf-8")

    return module_dir


def main() -> int:
    parser = argparse.ArgumentParser(description="Scaffold a new TESS modular monolith module.")
    parser.add_argument("module_name", help="Snake-case module name (e.g., piggy, legal)")
    args = parser.parse_args()
    try:
        created = scaffold_module(args.module_name)
    except (ValueError, FileExistsError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    print(f"Created module scaffold at {created}")
    print("Note: Not auto-registered in app/main.py. See README.md for manual registration.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

