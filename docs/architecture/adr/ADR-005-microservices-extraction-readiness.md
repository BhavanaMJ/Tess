# ADR-005: Microservices Extraction Readiness

- **Status:** Accepted
- **Date:** 2026-12-11
- **Context:** Major TESS modules such as **Smart Wardrobe** and **Piggy** have standalone product potential and may eventually be deployed as independent services with dedicated databases and standalone frontends.
- **Decision:** Design every major module to be **extraction-ready** within the monolith: isolated `/api/v1/<module>/` namespaces, module-owned tables without cross-module SQL foreign keys, `user_id` as an opaque identity reference, environment-configurable storage/AI adapters, and feature-sliced client apps (`flutter_app/lib/features/<module>/`).
- **Consequences:**
  - Extracting Smart Wardrobe or Piggy later becomes a mechanical 6-step packaging and routing exercise rather than a domain rewrite.
  - Modules that are inherently cross-domain aggregators (`future`, `proactive`) are explicitly recognized as High extraction complexity and will remain in the core monolith longest.

