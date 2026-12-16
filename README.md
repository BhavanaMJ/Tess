# TESS — Personal AI Companion & Agentic System

TESS is a multi-client personal AI assistant and evolving personal AI operating system built with a **FastAPI** backend, **Flutter** primary client, **Tauri** desktop interface, and **React Native (Expo)** mobile shell. It supports configurable local (**Ollama**) and cloud (**OpenRouter**) LLM providers, persistent memory/state via **Supabase** and local SQLite, and a confirmation-gated agent tool router.

---

## Problem Statement

Most AI assistants are stateless chat wrappers disconnected from a user's daily workflows and local environment. TESS explores a unified personal AI architecture that combines conversational assistance, proactive interventions, domain-specific productivity/wardrobe modules, and risk-tiered external tool execution under explicit user confirmation.

---

## System Architecture

```mermaid
flowchart LR
    subgraph Clients
        FL["Flutter App (flutter_app/)"]
        DT["Tauri Desktop (desktop/)"]
        MB["Expo Mobile (mobile/)"]
    end

    subgraph Backend["FastAPI Backend (backend/app/)"]
        API["16 API Routers (/api/v1/*)"]
        SVC["Domain & Agent Services"]
        CORE["Auth, Config, Local DB, Logging"]
    end

    subgraph AI["AI & Data Layer"]
        LLM["Ollama (Local) / OpenRouter (Cloud)"]
        DB["Supabase PostgreSQL + Local DB"]
    end

    Clients --> API
    API --> SVC
    SVC --> CORE
    SVC --> LLM
    CORE --> DB
```

---

## Verified Implemented Components

### 1. Backend (`backend/`)
- **Framework:** FastAPI (`0.111.0`), Uvicorn, Pydantic v2, `pydantic-settings`.
- **API Routers (`backend/app/api/`):**
  - Core & Agentic: `endpoints.py`, `agent.py`, `companion.py`, `proactive.py`, `future.py`, `productivity.py`, `voice.py`, `screen.py`.
  - Wardrobe Domain: `wardrobe.py`, `wardrobe_capture.py`, `wardrobe_import.py`, `wardrobe_laundry.py`, `wardrobe_outfit.py`, `wardrobe_calendar.py`, `wardrobe_insights.py`, `wardrobe_wishlist.py`.
- **Services (`backend/app/services/`):** Modular service layer covering `agent/`, `ai/`, `companion/`, `future/`, `proactive/`, `productivity/`, `screen/`, `tools/`, `voice/`, and `wardrobe/`.
- **Core (`backend/app/core/`):** Configuration (`config.py`), authentication (`auth.py`), local database fallback (`local_db.py`), and rotating logging with sensitive-data masking (`logging_config.py`).

### 2. Client Applications
- **Flutter (`flutter_app/`):** Primary cross-platform client (Dart/Flutter) with Android and web configurations (`pubspec.yaml`, `lib/`, `test/`).
- **Desktop (`desktop/`):** Tauri + Vite + TypeScript desktop application (`src/`, `src-tauri/`).
- **Mobile (`mobile/`):** Early React Native + Expo shell (`App.tsx`).

### 3. Testing & CI/CD
- **Backend Tests (`backend/tests/`):** 16 `pytest` test modules (`test_agent.py`, `test_api.py`, `test_future.py`, `test_proactive.py`, `test_phase8.py`–`test_phase10.py`, and `test_wardrobe*.py`).
- **GitHub Actions (`.github/workflows/`):** Automated CI pipelines for `backend.yml`, `desktop.yml`, and `flutter.yml`.

---

## Project Structure

```text
Tess/
├── backend/              # FastAPI application, migrations, schema.sql, and pytest suite
├── flutter_app/          # Primary Flutter/Dart cross-platform client
├── desktop/              # Tauri + TypeScript + Vite desktop client
├── mobile/               # React Native + Expo client shell
├── docs/                 # Architecture and phase documentation
├── scripts/              # Utility scripts
├── .github/workflows/    # CI workflows (backend, desktop, flutter)
├── LICENSE               # Repository license
└── PHASE*.md             # Historical phase implementation, learning, and test reports
```

---

## Setup & Installation

### Prerequisites
- Python 3.10+
- Flutter SDK (for `flutter_app/`) and/or Node.js 18+ & Rust (for `desktop/`)
- Ollama (for local LLM inference) or an OpenRouter API key
- Supabase project (or local database configuration)

### 1. Environment Configuration
```bash
cp .env.example .env
# Configure Supabase credentials and AI provider (AI_PROVIDER=ollama or openrouter)
```

### 2. Run Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### 3. Run Flutter Client
```bash
cd flutter_app
flutter pub get
flutter run
```

---

## Testing

```bash
cd backend
pytest
```

---

## Implementation Status & Known Limitations

- **Implemented:** FastAPI multi-router backend, confirmation-gated tool router design, local/cloud AI provider configuration, Supabase + local DB integration, Flutter/Tauri client codebases, and 16 backend pytest modules.
- **Known Limitations:**
  - CORS in `backend/app/main.py` currently uses `allow_origins=["*"]` for local development and must be restricted before production deployment.
  - Historical phase reports (`PHASE*.md`) remain in the repository root as engineering records.
  - External integrations (e.g., OpenProject or local Ollama models) require local configuration and running services.

---

## License

See [LICENSE](LICENSE).

