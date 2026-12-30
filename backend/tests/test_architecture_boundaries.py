"""Static Architecture Boundary Tests for TESS Modular Monolith.

Enforces the rules defined in docs/architecture/02_tess_architecture_standard.md:
1. No API-to-API imports.
2. No core/ -> domain module imports.
3. No unauthorized cross-module database table accesses.
4. No circular dependencies between domain modules.
"""

import ast
import os
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Set, Tuple

APP_ROOT = Path(__file__).resolve().parent.parent / "app"

# Canonical table ownership map
TABLE_OWNERS: Dict[str, str] = {
    # Core / Identity / Chat
    "profiles": "core",
    "device_tokens": "core",
    "user_devices": "chat",
    "conversations": "chat",
    "messages": "chat",
    "memories": "chat",
    # Productivity
    "productivity_connections": "productivity",
    "productivity_tasks": "productivity",
    "productivity_events": "productivity",
    # Future
    "future_predictions": "future",
    "future_events": "future",
    "future_scenarios": "future",
    "scenario_events": "future",
    "counterfactuals": "future",
    "behavioral_snapshots": "future",
    "prediction_evaluations": "future",
    "forecast_model_versions": "future",
    "intervention_evaluations": "future",
    # Proactive
    "interventions": "proactive",
    # Companion
    "companion_preferences": "companion",
    "companion_routines": "companion",
    "companion_milestones": "companion",
    "companion_activity": "companion",
    # Agent
    "agent_plans": "agent",
    "agent_steps": "agent",
    "action_confirmations": "agent",
    # Wardrobe
    "wardrobe_categories": "wardrobe",
    "wardrobe_items": "wardrobe",
    "wardrobe_capture_jobs": "wardrobe",
    "wardrobe_garment_candidates": "wardrobe",
    "wardrobe_bulk_import_batches": "wardrobe",
    "wardrobe_bulk_import_files": "wardrobe",
    "laundry_batches": "wardrobe",
    "laundry_batch_items": "wardrobe",
    "wardrobe_laundry_history": "wardrobe",
    "outfits": "wardrobe",
    "outfit_items": "wardrobe",
    "outfit_wear_history": "wardrobe",
    "outfit_recommendations": "wardrobe",
    "outfit_plans": "wardrobe",
    "outfit_calendar_wear_records": "wardrobe",
    "weather_cache": "wardrobe",
    "wardrobe_style_preferences": "wardrobe",
    "wishlist_items": "wardrobe",
    # Piggy
    "piggy_accounts": "piggy",
    "piggy_transactions": "piggy",
    "piggy_savings_jars": "piggy",
    "piggy_budgets": "piggy",
    "piggy_bills": "piggy",
    "piggy_categories": "piggy",
    "piggy_subcategories": "piggy",
    "piggy_transaction_attachments": "piggy",
    "piggy_jar_activities": "piggy",
    "piggy_budget_plans": "piggy",
    "piggy_budget_category_limits": "piggy",
    "piggy_budget_alerts": "piggy",
    "piggy_budget_history": "piggy",
    "piggy_reminders": "piggy",
    "piggy_recurring_schedules": "piggy",
    "piggy_recurring_occurrences": "piggy",
    "piggy_intelligence_insights": "piggy",
    "piggy_wishlist_items": "piggy",
    "piggy_purchase_plans": "piggy",
    "piggy_challenges": "piggy",
    "piggy_challenge_milestones": "piggy",
    "piggy_savings_streaks": "piggy",
    "piggy_savings_streak_milestones": "piggy",
    "piggy_financial_health_snapshots": "piggy",
    "piggy_simulations": "piggy",
    "piggy_emergency_funds": "piggy",
    "piggy_emergency_fund_activities": "piggy",
    "piggy_journal_entries": "piggy",
    "orna_categories": "orna",
    "orna_items": "orna",
    "orna_photos": "orna",
    "orna_metal_details": "orna",
    "orna_gemstone_details": "orna",
    "orna_wear_events": "orna",

}

# Zero API-to-API imports allowed
TEMPORARY_API_TO_API_EXCEPTIONS: Set[Tuple[str, str]] = set()

TEMPORARY_CROSS_TABLE_EXCEPTIONS: Set[Tuple[str, str]] = {
    # Pre-existing cross-module reads/writes documented in Stage 1 Audit
    ("future", "productivity_tasks"),
    ("future", "productivity_events"),
    ("future", "interventions"),
    ("future", "agent_plans"),
    ("proactive", "profiles"),
    ("companion", "memories"),
    ("tools", "productivity_connections"),
}


def _iter_python_files() -> List[Path]:
    return sorted(p for p in APP_ROOT.rglob("*.py") if "__pycache__" not in p.parts)


def _module_name_from_path(path: Path) -> str:
    rel = path.relative_to(APP_ROOT.parent).with_suffix("")
    parts = list(rel.parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def _domain_of_file(path: Path) -> str:
    rel = path.relative_to(APP_ROOT)
    parts = rel.parts
    if parts[0] == "core":
        return "core"
    if parts[0] == "platform":
        return "platform"
    if parts[0] == "services" and len(parts) >= 2:
        if parts[1] == "db.py":
            return "chat"
        return parts[1].replace(".py", "")
    if parts[0] == "api" and len(parts) >= 2:
        name = parts[1].replace(".py", "")
        if name.startswith("wardrobe"):
            return "wardrobe"
        if name == "endpoints":
            return "chat"
        return name
    return parts[0].replace(".py", "")


def _extract_imports(tree: ast.AST) -> List[str]:
    imports: List[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imports.append(node.module)
    return imports


def test_no_unauthorized_api_to_api_imports():
    """API routers must not import other API routers."""
    violations = []
    for path in _iter_python_files():
        mod = _module_name_from_path(path)
        if not mod.startswith("app.api."):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for imp in _extract_imports(tree):
            if imp.startswith("app.api.") and imp != mod:
                if (mod, imp) not in TEMPORARY_API_TO_API_EXCEPTIONS:
                    violations.append(f"{mod} -> {imp}")
    assert not violations, f"Forbidden API-to-API imports detected: {violations}"


def test_core_does_not_import_domain_modules():
    """app.core.* must never depend on domain services, schemas, or API routers."""
    # Temporary backward-compatibility re-export shim for LocalWardrobeDB
    allowed_shims = {("app.core.local_db", "app.services.wardrobe.local_db")}
    violations = []
    for path in _iter_python_files():
        mod = _module_name_from_path(path)
        if not mod.startswith("app.core"):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for imp in _extract_imports(tree):
            if imp.startswith(("app.services.", "app.api.", "app.schemas.")):
                if (mod, imp) not in allowed_shims:
                    violations.append(f"{mod} -> {imp}")
    assert not violations, f"Core-to-domain imports detected: {violations}"


def test_no_unauthorized_cross_module_table_access():
    """Modules must only query tables they own (excluding approved temporary exceptions)."""
    violations = []
    for path in _iter_python_files():
        domain = _domain_of_file(path)
        if domain in ("main", "schemas"):
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "table"
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
            ):
                table_name = node.args[0].value
                owner = TABLE_OWNERS.get(table_name)
                if owner and owner != domain:
                    if (domain, table_name) not in TEMPORARY_CROSS_TABLE_EXCEPTIONS:
                        violations.append(f"{path.relative_to(APP_ROOT)} ({domain}) -> table('{table_name}', owner={owner})")
    assert not violations, f"Unauthorized cross-module table accesses: {violations}"


def test_no_circular_service_module_dependencies():
    """Domain service packages must form a DAG with no circular dependencies."""
    graph: Dict[str, Set[str]] = defaultdict(set)
    for path in _iter_python_files():
        rel = path.relative_to(APP_ROOT)
        if rel.parts[0] != "services" or len(rel.parts) < 2:
            continue
        src_domain = _domain_of_file(path)
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for imp in _extract_imports(tree):
            if imp.startswith("app.services."):
                parts = imp.split(".")
                if len(parts) >= 3:
                    dst_domain = "chat" if parts[2] == "db" else parts[2]
                    if dst_domain != src_domain:
                        graph[src_domain].add(dst_domain)

    # Standard DFS cycle detection
    visited: Set[str] = set()
    stack: Set[str] = set()
    cycles: List[str] = []

    def dfs(node: str, trail: List[str]) -> None:
        visited.add(node)
        stack.add(node)
        for nxt in graph.get(node, ()):
            if nxt not in visited:
                dfs(nxt, trail + [nxt])
            elif nxt in stack:
                cycles.append(" -> ".join(trail + [nxt]))
        stack.remove(node)

    for node in list(graph.keys()):
        if node not in visited:
            dfs(node, [node])

    assert not cycles, f"Circular service dependencies detected: {cycles}"

