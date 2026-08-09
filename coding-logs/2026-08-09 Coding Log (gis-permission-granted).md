# Coding Log — Path 4: GIS data-owner permission recorded (local display)

**Date:** 2026-08-09 · **Branch:** `feat/gis-permission-granted` · **Parent:** `8596ef2` (main)
**Lifecycle:** g-coding (TDD guard → 2-tier QCHECK loop-until-dry, 6 rounds)

## Goal

The data owner (the user) authorized activating the REAL Rayong pipe GIS. Record that grant so the
code's honesty gate is satisfied — WITHOUT publishing geometry to the PUBLIC repo. Owner chose
**local-only** (display to POC evaluators; bundle stays git-ignored, not redistributed/committed).

## What is COMMITTED (this PR — 3 files, no product code, no geometry, no tokens)

- `docs/data/pipe-ry-provenance.md`: Permission status **PENDING → GRANTED (local display),
  2026-08-09**, grantor Subhaj Limanond (dataset owner); scope transform + display to POC
  evaluators; bundle stays local, NOT redistributed/committed/hosted; widening to redistribution
  needs a NEW grant. All non-claims + the serve-time FAIL-CLOSED boundary + the
  hashes-stay-out-of-the-committed-doc rule are byte-preserved.
- `docs/demo-coverage.md`: the optional-gates GIS line + bottom-line now say permission recorded
  (local display); the 6 GIS proofs stay OPTIONAL / non-scored (the grant does not promote them;
  scored 16 accepted at `PIPE_GIS_ENABLED=0`).
- `api/tests/test_evidence_docs.py`: new `test_provenance_permission_is_recorded` pinning the grant
  contract, the case-insensitive ACTUAL absence of any 64-hex approval value, the non-claims +
  fail-closed 404-off/503-on semantics; plus hardening of the existing coverage guard's GIS scope.

## What stays LOCAL (never committed)

- The rebuilt bundle in git-ignored `data/curated/pipe_ry/` (full=9273, focus=19, binding pipe_id=4926).
- The two approval values, provisioned via env at activation (computed independently from the
  delivered `.shp`+sidecars — audit: POLYLINE, 9273, EPSG:32647):
  `PIPE_GIS_APPROVED_SOURCE_FINGERPRINT` and `PIPE_GIS_APPROVED_BUNDLE_SHA256`.

## TDD + QCHECK (2-tier: Codex gpt-5.6-sol + Opus, loop-until-dry — 6 rounds)

RED (guard vs PENDING doc) → GREEN. The DOCUMENT was confirmed correct by BOTH tiers in every
round; the churn was the guard's regression-robustness on prose. Codex drove 14+ mutation classes:
R1 (guard under-specified + demo-coverage "NOT scored UNTIL permission" staleness); R2 (lowercase-only
hash check, existence-only scope/non-claims); R3 (0x-prefixed hash bypass, split-negation local-only,
added-positive operational-GIS, demo-coverage scope not local-bound); R4 (case-sensitive PENDING,
stale bottom-line); R5 (line-133 revert unguarded, 404/503 semantics, customer-SIMULATED clause
deletion via adjacent line, portal/download not forbidden, widen-policy inversion). Every fix was
verified with deterministic mutation tests (real doc passes; the concrete bad-doc mutation fails).
**R6 DRY on both tiers.** Safety verified every round: exactly 3 files staged, bundle dir
git-ignored, no `57789296…`/`566a6b1d…` in any tracked file.

Convergence note: a regex regression-guard is not (and cannot be) a tamper-proof semantic validator
of prose; the authoritative honesty safeguard is the unanimous two-tier PROSE review confirming the
actual documents are correct. The guard now catches every realistic ACCIDENTAL regression class.

## Post-merge activation (operational, not committed)

`PIPE_GIS_ENABLED=1 PIPE_GIS_APPROVED_SOURCE_FINGERPRINT=<fp> PIPE_GIS_APPROVED_BUNDLE_SHA256=<bh>
EVIDENCE_DIR=<external> make demo-acceptance-3x` — compose forwards the flag + tokens and the bundle
rides the `../data/curated:ro` mount; the 6 GIS proofs then RUN (37 pass), producing a
`PIPE_GIS_ENABLED=1` acceptance manifest at the new SHA + recorded bundle hash.
