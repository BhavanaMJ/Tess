# 02 — AI Gateway Standard

## Design
`PlatformAIGateway` (`backend/app/platform/ai_gateway.py`) wraps `app.services.ai` (`BaseAIProvider`, `OllamaProvider`, `OpenRouterProvider`) without duplicating provider code.

## Request & Response Contracts
- `AIRequest`: `prompt`, optional `system_prompt`, `preferred_provider` (`"ollama"` | `"openrouter"`), `model`, `allow_fallback` (default `True`), `metadata`.
- `AIResponse`: `content`, `provider`, `model`, `fallback_used`, `latency_ms`.
- `AIGatewayError`: Raised when all configured providers in the route fail.

## Routing & Local-First Fallbacks
1. Default primary provider comes from `settings.ai_provider` (defaults to `"ollama"`).
2. If primary is `"openrouter"` and fails with `allow_fallback=True`, the gateway automatically falls back to `"ollama"`.
3. If primary is `"ollama"` and `settings.openrouter_api_key` is configured, `"openrouter"` acts as optional fallback.
4. Modules whose core functionality does not require AI (e.g., Piggy CRUD/budgets) must never require `PlatformAIGateway` to operate.

