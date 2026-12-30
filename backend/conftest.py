"""Test-only explicit development credential opt-in."""

import pytest


@pytest.fixture(autouse=True)
def enable_test_dev_tokens(monkeypatch):
    monkeypatch.setenv("TESS_ALLOW_DEV_TOKENS", "1")
