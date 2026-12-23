"""Tests for Stage 4 Platform Infrastructure (AI Gateway, Storage, Notifications, Module Registry)."""

from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient
import pytest

from app.platform.ai_gateway import AIGatewayError, AIRequest, PlatformAIGateway
from app.platform.module_registry import ModuleDescriptor, ModuleRegistry
from app.platform.notifications import (
    BasePushProvider,
    NotificationCategory,
    NotificationCreate,
    NotificationPriority,
    PlatformNotificationService,
)
from app.platform.storage import (
    LocalDiskStorage,
    StorageNotFoundError,
    StorageSecurityError,
    StorageValidationError,
)
from app.services.ai.base import BaseAIProvider


class _FakeProvider(BaseAIProvider):
    def __init__(self, reply: str = "ok", fail: bool = False, model: str = "fake-1") -> None:
        self.reply = reply
        self.fail = fail
        self.model = model

    async def chat(self, message: str) -> str:
        if self.fail:
            raise RuntimeError("provider down")
        return f"{self.reply}: {message}"


@pytest.mark.asyncio
async def test_ai_gateway_routing_and_fallback():
    gw = PlatformAIGateway(
        providers={
            "openrouter": _FakeProvider(fail=True, model="or-1"),
            "ollama": _FakeProvider(reply="local", model="llama3.2:1b"),
        }
    )
    res = await gw.generate(
        AIRequest(prompt="hello", system_prompt="be concise", preferred_provider="openrouter")
    )
    assert res.provider == "ollama"
    assert res.fallback_used is True
    assert "local: be concise" in res.content

    with pytest.raises(AIGatewayError):
        await gw.generate(
            AIRequest(prompt="hello", preferred_provider="openrouter", allow_fallback=False)
        )


def test_local_disk_storage_crud_and_security(tmp_path):
    storage = LocalDiskStorage(root_dir=str(tmp_path), max_bytes=1024, allowed_extensions={".txt", ".pdf"})

    meta = storage.save("legal", "user_1", "contract.txt", b"hello world", content_type="text/plain")
    assert meta.size_bytes == 11
    assert storage.exists("legal", "user_1", meta.key)
    assert storage.retrieve("legal", "user_1", meta.key) == b"hello world"
    assert storage.get_metadata("legal", "user_1", meta.key).sha256 == meta.sha256

    # User isolation
    assert not storage.exists("legal", "user_2", meta.key)

    # Delete
    assert storage.delete("legal", "user_1", meta.key) is True
    assert storage.delete("legal", "user_1", meta.key) is False
    with pytest.raises(StorageNotFoundError):
        storage.retrieve("legal", "user_1", meta.key)

    # Validation & security
    with pytest.raises(StorageValidationError):
        storage.save("legal", "user_1", "empty.txt", b"")
    with pytest.raises(StorageValidationError):
        storage.save("legal", "user_1", "bad.exe", b"mz")
    with pytest.raises(StorageValidationError):
        storage.save("legal", "user_1", "big.txt", b"x" * 2048)
    with pytest.raises(StorageSecurityError):
        storage.retrieve("legal", "../etc", "passwd")


def test_platform_notifications_and_push_fallback():
    class _FailingPush(BasePushProvider):
        def dispatch(self, record):
            raise RuntimeError("FCM unreachable")

    svc = PlatformNotificationService(push_provider=_FailingPush())
    rec = svc.send(
        NotificationCreate(
            user_id="user_1",
            title="Budget Alert",
            message="Groceries exceeded 90%",
            category=NotificationCategory.FINANCE,
            priority=NotificationPriority.HIGH,
        )
    )
    assert rec.delivery_status == "PUSH_ERROR_IN_APP_SAVED"
    assert len(svc.list_for_user("user_1", unread_only=True, category=NotificationCategory.FINANCE)) == 1

    svc.mark_read("user_1", rec.id)
    assert svc.list_for_user("user_1", unread_only=True) == []


def test_module_registry_mount_and_disable():
    r_enabled = APIRouter()

    @r_enabled.get("/ping")
    def ping():
        return {"pong": True}

    r_disabled = APIRouter()

    @r_disabled.get("/ping")
    def ping_disabled():
        return {"pong": False}

    registry = ModuleRegistry()
    registry.register(ModuleDescriptor(name="alpha", prefix="/api/v1/alpha", router=r_enabled, enabled=True))
    registry.register(ModuleDescriptor(name="beta", prefix="/api/v1/beta", router=r_disabled, enabled=False))

    app = FastAPI()
    mounted = registry.mount_all(app)
    assert mounted == ["alpha"]

    client = TestClient(app)
    assert client.get("/api/v1/alpha/ping").status_code == 200
    assert client.get("/api/v1/beta/ping").status_code == 404

