# ADR-006: Local-First and Zero-Cost Development Principles

- **Status:** Accepted
- **Date:** 2026-12-11
- **Context:** TESS's existing architecture prioritizes local-first, zero-cost operation: `OllamaProvider` (`llama3.2:1b`, `moondream:latest`), `LocalNeuralVisionProvider` (U2-Net + CIELAB color analysis), `LocalWardrobeDB` (SQLite with WAL mode), local media disk storage (`backend/app/media/wardrobe/`), and shell-based lifecycle scripts (`scripts/start_backend.sh`, `scripts/backup_db.sh`).
- **Decision:** All existing and future modules must preserve local-first, zero-cost development and execution as a first-class requirement. Paid cloud services (OpenRouter, hosted Supabase, cloud object storage) must remain optional adapters behind `platform/` interfaces, and non-AI core module features must operate cleanly even when AI providers are unavailable.
- **Consequences:**
  - Developers and users can run TESS locally without paid API keys or cloud lock-in.
  - New modules (e.g., Piggy, Legal Assistant) must support local SQLite/Postgres and local Ollama models out of the box.

