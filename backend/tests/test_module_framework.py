"""Tests for the Stage 4 Reusable Module Scaffold Generator."""

import importlib.util
from pathlib import Path
import sys
from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest

_REPO_ROOT = str(Path(__file__).resolve().parent.parent.parent)
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from scripts.scaffold_module import scaffold_module, validate_module_name


def test_module_name_validation():
    assert validate_module_name("sample_mod") == "sample_mod"
    for bad in ("Sample", "123mod", "bad-name", "core", "platform", "shared", "a"):
        with pytest.raises(ValueError):
            validate_module_name(bad)


def test_scaffold_module_structure_and_execution(tmp_path):
    pkg_root = tmp_path / "app" / "modules"
    pkg_root.mkdir(parents=True)
    (tmp_path / "app" / "__init__.py").write_text("", encoding="utf-8")
    (pkg_root / "__init__.py").write_text("", encoding="utf-8")

    created = scaffold_module("sample_fin", modules_root=pkg_root)
    for rel in (
        "__init__.py",
        "config.py",
        "README.md",
        "api/router.py",
        "domain/entities.py",
        "repositories/repository.py",
        "services/service.py",
        "schemas/models.py",
        "tests/test_sample_fin.py",
    ):
        assert (created / rel).is_file(), f"Missing {rel}"

    # Must refuse to overwrite existing directory
    with pytest.raises(FileExistsError):
        scaffold_module("sample_fin", modules_root=pkg_root)

    # Dynamically load generated module and verify endpoints & user isolation
    sys.path.insert(0, str(tmp_path))
    try:
        spec = importlib.util.spec_from_file_location("app.modules.sample_fin", created / "__init__.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules["app.modules.sample_fin"] = mod
        spec.loader.exec_module(mod)

        app = FastAPI()
        app.include_router(mod.module_descriptor.router, prefix=mod.module_descriptor.prefix)
        client = TestClient(app)

        assert client.get("/api/v1/sample_fin/health").status_code == 200
        create_res = client.post(
            "/api/v1/sample_fin/items",
            json={"title": "Test Item"},
            headers={"Authorization": "Bearer dev-token"},
        )
        assert create_res.status_code == 201
        assert create_res.json()["title"] == "Test Item"

        other_res = client.get(
            "/api/v1/sample_fin/items",
            headers={"Authorization": "Bearer dev-other"},
        )
        assert other_res.status_code == 200
        assert other_res.json() == []
    finally:
        sys.path.remove(str(tmp_path))
        for k in list(sys.modules):
            if k.startswith("app.modules.sample_fin"):
                sys.modules.pop(k, None)
