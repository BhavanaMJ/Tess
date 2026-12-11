# Deliverable 7: Updated Architecture Roadmap

## Completed (Stages 1–3)
- **Stage 1:** Complete repository audit, 6 governance documents, and ADR-001 through ADR-006.
- **Stage 2:** Static AST boundary tests (`test_architecture_boundaries.py`), centralized `app.core.auth`, zero API-to-API imports, `LocalWardrobeDB` relocated to `app/services/wardrobe/local_db.py`, `AgentService` decoupled via `app.platform.events.event_bus`.
- **Stage 3:** Wardrobe `laundry_service` & `outfit_service` unified on `LocalWardrobeDB` via `WardrobeService.update_item_fields()`; `InProcessEventBus` hardened with deduplication, async dispatch, and failure observability; all 10 pre-existing backend test failures resolved.
- **Stage 4:** Platform AI Gateway (`ai_gateway.py`), Storage Abstraction (`storage.py`), Notification Service (`notifications.py`), Module Registry (`module_registry.py`), and safe Module Scaffold Generator (`scripts/scaffold_module.py`) implemented and verified (172 backend tests passing).

## Next Milestones (Prioritized)
1. **Next Feature Stage — Piggy (Personal Finance):**
   - Scaffold `backend/app/modules/piggy/` via `scripts/scaffold_module.py piggy` and build with independent domain ownership, SQLite + Supabase support, and zero cross-module table access.
2. **Incremental Cleanup (P1–P2):**
   - Replace `future -> productivity` direct table reads with `ProductivityService` read contracts (from Deliverable 4).
   - Consolidate `memories` ownership between `DBService` and `CompanionService`.
   - Guard `app.core.auth._resolve_dev_user` behind an explicit `ENVIRONMENT` setting before cloud deployment.
3. **Future Extraction (Deferred Until Needed):**
   - Extract **Smart Wardrobe** or **Piggy** into standalone FastAPI services only when independent scaling or release cadence justifies separate deployments.

