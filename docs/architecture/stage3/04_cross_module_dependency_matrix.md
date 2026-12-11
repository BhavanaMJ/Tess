# Deliverable 4: Cross-Module Dependency Remediation Matrix

Audit of all remaining entries in `TEMPORARY_CROSS_TABLE_EXCEPTIONS` (`backend/tests/test_architecture_boundaries.py`):

| Consumer Module | Table Accessed | Owning Module | Why Direct Access Exists | Target Interface / Repository | Removal Strategy | Priority |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `future` | `productivity_tasks` | `productivity` | `behavioral_model.py` & `evaluation.py` query historical task completion directly. | `ProductivityService.get_tasks_for_window()` | Expose read DTO method on `ProductivityService` (or `ProductivityReadContract`). | **P1** |
| `future` | `productivity_events` | `productivity` | `behavioral_model.py` & `evaluation.py` read event logs directly. | `ProductivityService.get_events_for_window()` | Expose read DTO method or subscribe `future` to `productivity.*` events. | **P1** |
| `future` | `interventions` | `proactive` | `behavioral_model.py` & `intervention_effectiveness.py` measure intervention acceptance. | `InterventionService.get_interventions_for_window()` | Inject `InterventionService` read interface or emit `proactive.intervention.*` events. | **P2** |
| `future` | `agent_plans` | `agent` | `behavioral_model.py` & `intervention_effectiveness.py` count executed plans. | `AgentService.get_plan_history()` | Expose read-only plan summary DTO or consume `agent.plan.*` events. | **P2** |
| `companion` | `memories` | `chat` (`DBService`) | `companion/service.py` reads/writes `memories` alongside `DBService`. | `MemoryRepository` (owned by `companion` or `knowledge`) | Consolidate `memories` ownership into `companion` (or future `knowledge` module) and remove from `DBService`. | **P1** |
| `proactive` | `profiles` | `core` | `intervention_service.py` reads `proactive_enabled` and `minimum_intervention_priority`. | `CoreProfileService` / `UserPreferencesProvider` | Move preference lookup to a `core/identity` service or `companion_preferences`. | **P2** |
| `tools` | `productivity_connections` | `productivity` | `tools/builtin/openproject.py` fetches OpenProject credentials directly. | `ProductivityService.get_connection(provider)` | Pass connection config via `ToolContext` or `ProductivityService` interface. | **P2** |

