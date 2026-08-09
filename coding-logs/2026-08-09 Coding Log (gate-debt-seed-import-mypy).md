# Coding Log — clear pre-existing gate debt (seed_db import + api mypy nits)

**Date:** 2026-08-09 · **Branch:** `fix/gate-debt-seed-import-mypy` · **Parent:** `07b535f` (main)
**Lifecycle:** g-coding (TDD, 2-tier QCHECK — Tier-2 = Codex per operator directive)

## What & why

Two pre-existing gate failures surfaced when Path 2 ran "all source/package gates" (neither
demo-affecting; the acceptance E2E was green throughout):

1. **`cd simulator && pytest` → 3 fails** (`test_roster.py`): `scripts/seed_db.py:31` did a bare
   `from map_ta_phut_customer_profile import …` that only resolves when scripts/ is the script's own
   `sys.path[0]` (direct `python scripts/seed_db.py`), NOT when imported as `scripts.seed_db`.
   Introduced by PR-I (which added that sibling module).
2. **`cd api && mypy .` → 2 `no-any-return`** (`test_build_pipe_gis.py:140,163`): api mypy treats
   `scripts.build_pipe_gis` as `Any` (`ignore_missing_imports`; scripts is a build-time tool off
   `mypy_path`), so the helpers' genuinely-`str`/`dict` returns read as `Any`. From PR-G.

## Fix (2 files, behavior-neutral)

1. `scripts/seed_db.py`: added `sys.path.insert(0, str(ROOT / "scripts"))` — mirrors the existing
   line-24 `sys.path.insert(simulator/)` idiom — so the bare import resolves both as a script AND as
   `scripts.seed_db`. No seeding logic touched. Verified no shadowing: the scripts/ module names
   (`backfill_history`, `build_*`, `migrate`, `map_ta_phut_customer_profile`, `seed_db`) don't
   collide with any installed/stdlib module, and scripts/ has no `app` package so the documented
   `api/app` vs `simulator/app` collision is untouched (`app.config` still → `simulator/app`).
2. `api/tests/test_build_pipe_gis.py`: `from typing import Any, cast`; `cast(str, …)` /
   `cast("dict[str, Any]", …)` around the two returns — truthful re-assertions of the real builder
   signatures (`build_bundle -> dict[str, Any]`, `source_snapshot_fingerprint -> str`).

## TDD / verify

RED confirmed: simulator 3 fail (ModuleNotFoundError), api mypy 2 errors. GREEN:
- `cd api && mypy .` → clean (62 files); `test_build_pipe_gis.py` → 49 passed.
- `cd simulator && ../api/.venv/bin/python -m pytest` → **48 passed** (was 3 fail); the 3 seed-oracle
  tests now RUN (not skipped — api venv has psycopg) and pass.
- 3× flakiness stable; ruff clean (api + scripts + simulator).
- **QCHECK 2-tier, Round 1 DRY:** Tier-1 Opus + **Tier-2 Codex `gpt-5.6-sol`** both NO FINDINGS
  ABOVE LOW (no shadow, casts truthful, behavior-neutral, scope confined to 2 files).

## Note — Gate A2 re-bind (optional, NOT run)

`seed_db.py` is a runtime script, so the PIPE_GIS/warm Gate A2 acceptance at `b8cad1b` is technically
a changed candidate now. The change is behavior-neutral (seeding output identical; the seed service
runs the script directly, unaffected), so a fresh warm `demo-acceptance-3x` re-bind is optional —
deferred unless requested.
