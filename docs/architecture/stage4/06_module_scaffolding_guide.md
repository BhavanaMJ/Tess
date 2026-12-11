# 06 — Module Scaffolding Guide

Use `scripts/scaffold_module.py` to generate a compliant, isolated module skeleton without copying another module's business logic.

## Usage
```bash
python3 scripts/scaffold_module.py <module_name>
```

## Safety Guarantees
- Validates `module_name` against `^[a-z][a-z0-9_]{1,30}$` and rejects reserved names (`core`, `platform`, `shared`, `api`, `main`, etc.).
- Refuses to overwrite an existing module directory (`FileExistsError`).
- Does **not** automatically modify `backend/app/main.py`; prints the manual registration snippet in the generated `README.md`.

## Verification
Run the generated module tests immediately after scaffolding:
```bash
cd backend && python3 -m pytest app/modules/<module_name>/tests/ -v
```

