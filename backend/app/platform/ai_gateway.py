"""Standardized Platform AI Gateway for TESS.

Wraps the existing `app.services.ai` provider abstraction (`OllamaProvider`,
`OpenRouterProvider`) to provide model routing, fallback handling, structured
request/response contracts, latency observability, and local-first defaults
without requiring paid APIs.
"""

import logging
import time
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field

from app.core.config import settings
from app.services.ai.base import BaseAIProvider
from app.services.ai.ollama import OllamaProvider
from app.services.ai.openrouter import OpenRouterProvider

logger = logging.getLogger(__name__)


class AIGatewayError(RuntimeError):
    """Raised when AI generation fails across all configured providers."""


class AIRequest(BaseModel):
    prompt: str = Field(..., min_length=1)
    system_prompt: Optional[str] = None
    preferred_provider: Optional[str] = None  # "ollama" | "openrouter"
    model: Optional[str] = None
    allow_fallback: bool = True
    metadata: Dict[str, Any] = Field(default_factory=dict)


class AIResponse(BaseModel):
    content: str
    provider: str
    model: str
    fallback_used: bool = False
    latency_ms: int = 0


class PlatformAIGateway:
    """Provider-independent AI gateway with local-first routing and optional fallback."""

    def __init__(self, providers: Optional[Dict[str, BaseAIProvider]] = None) -> None:
        self._custom_providers = providers

    def _build_provider(self, name: str, model_override: Optional[str] = None) -> BaseAIProvider:
        if self._custom_providers is not None:
            if name not in self._custom_providers:
                raise ValueError(f"Provider '{name}' is not configured.")
            return self._custom_providers[name]

        key = name.lower().strip()
        if key == "ollama":
            return OllamaProvider(
                base_url=settings.ollama_base_url,
                model=model_override or settings.ollama_model,
            )
        if key == "openrouter":
            if not settings.openrouter_api_key:
                raise ValueError("OpenRouter API key is not configured.")
            return OpenRouterProvider(
                api_key=settings.openrouter_api_key,
                model=model_override or (settings.openrouter_model or "openai/gpt-4o-mini"),
            )
        raise ValueError(f"Unknown AI provider: {name}")

    def _resolve_route(self, preferred: Optional[str]) -> list[str]:
        primary = (preferred or settings.ai_provider or "ollama").lower().strip()
        route = [primary]
        if primary != "ollama":
            route.append("ollama")
        elif settings.openrouter_api_key:
            route.append("openrouter")
        return route

    async def generate(self, request: AIRequest) -> AIResponse:
        full_prompt = (
            f"{request.system_prompt.strip()}\n\n{request.prompt}"
            if request.system_prompt
            else request.prompt
        )
        route = self._resolve_route(request.preferred_provider)
        errors: list[str] = []

        for idx, provider_name in enumerate(route):
            if idx > 0 and not request.allow_fallback:
                break
            start = time.monotonic()
            try:
                provider = self._build_provider(
                    provider_name,
                    model_override=request.model if idx == 0 else None,
                )
                content = await provider.chat(full_prompt)
                latency_ms = int((time.monotonic() - start) * 1000)
                model_name = getattr(provider, "model", request.model or "default")
                logger.info(
                    "[AIGateway] provider=%s model=%s fallback=%s latency_ms=%d",
                    provider_name,
                    model_name,
                    idx > 0,
                    latency_ms,
                )
                return AIResponse(
                    content=content,
                    provider=provider_name,
                    model=str(model_name),
                    fallback_used=idx > 0,
                    latency_ms=latency_ms,
                )
            except Exception as exc:
                err_detail = getattr(exc, "detail", str(exc))
                errors.append(f"{provider_name}: {err_detail}")
                logger.warning("[AIGateway] Provider '%s' failed: %s", provider_name, err_detail)

        raise AIGatewayError(f"All AI providers failed: {'; '.join(errors)}")


def get_ai_gateway() -> PlatformAIGateway:
    return PlatformAIGateway()

