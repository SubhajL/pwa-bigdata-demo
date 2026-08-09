# Coding Log — Incident lifetime race and rehearsal ordering

**Created:** 2026-08-09 11:32:34 +07
**Branch:** `fix/incident-lifetime-race`
**Base:** `origin/main@b0141ead6df7dba2aac99cd48eeb2f7b405e8cde`

## Exploration

Auggie semantic search was attempted with the required two-second deadline and timed out. Planning
therefore used direct file inspection plus exact-string searches, covering `CLAUDE.md`,
`POC_SPEC.md`, `web/src/screens/OperationsTwinScreen.tsx`,
`web/src/screens/OperationsTwinScreen.impact.test.tsx`,
`web/src/features/twin/useTwinSocket.ts`, `e2e/rehearsal/rehearsal.spec.ts`,
`e2e/playwright.rehearsal.config.ts`, `e2e/tests/scenario-transitions.spec.ts`,
`api/app/demo.py`, and `api/app/routes/demo.py`. Independent read-only exploration confirmed that
the backend replacement/query path is correct and the defect is client incident identity: impact,
drawer, and reset ownership use only `asset_id`, so a React-batched `P-2 recovery -> P-2 re-drop`
never exposes the intermediate null incident and can reuse stale state.

## Plan Draft A — Frontend episode identity plus complete rehearsal barriers

### Overview

Represent the active low-pressure incident as an episode identified by asset plus the pressure
frame's `observed_at`. Key impact-fetch ownership and drawer ownership to that episode, then make
the rehearsal close the full episode before starting and before stopping the recovery clock.

### Files to Change

- `web/src/screens/OperationsTwinScreen.tsx` — derive and use an incident episode key.
- `web/src/screens/OperationsTwinScreen.impact.test.tsx` — reproduce batched recovery/re-drop.
- `e2e/rehearsal/rehearsal.spec.ts` — full closure barrier and judge-order measurement.
- `e2e/playwright.rehearsal.config.ts` — keep timeout commentary aligned if ordering math changes.

### Implementation Steps

1. Add the batched same-asset recovery/re-drop test and confirm it fails because the old drawer
   remains eligible and no new impact request is issued.
2. Introduce an `activeIncident` value containing `assetId` and an episode key derived from the
   active pressure frame's `observed_at`.
3. Replace asset-only impact/drawer ownership with episode-key ownership while retaining the asset
   id for topology and GIS binding.
4. Run the focused Vitest test and confirm GREEN; minimally refactor names/comments.
5. Add `waitForIncidentClosed(page, timeout)` to require normal symbol, no footprint, no drawer,
   and zero affected-pipe markers in one bounded poll.
6. Start the critical-status timer concurrently, but run footprint -> immediate click -> drawer as
   its own ordered chain rather than waiting for critical before clicking.
7. Use the full closure helper after setup normal and as the measured recovery endpoint.
8. Run format, focused tests, typecheck, lint, build, E2E typecheck/list, live rehearsal, and 3x
   reliability gates.

Functions:

- `activeIncident` derivation — select newest active pressure drop and name its episode.
- `openImpactDrawer()` — bind the drawer to the current episode, never merely the asset.
- `waitForIncidentClosed(page, timeout)` — one bounded full-lifecycle termination barrier.
- rehearsal incident journey — measure footprint and drawer in judge order while critical timing
  proceeds independently from the same injection.

### Test Coverage

- `T7f batched recovery/re-drop starts fresh episode` — blocks stale drawer/detail and refetches.
- `Gate A2 rehearsal — judge sequence timed and archived` — proves ordered open and full closure.
- Existing `T7d/T7h` cases — preserve recovery and moved-asset clearing.

### Decision Completeness

- **Goal:** make every same-asset pressure re-drop a fresh 2.4 incident and make rehearsal timing
  begin/end only on complete incident boundaries.
- **Non-goals:** no Topic 1.3/1.5 work, no backend customer/topology change, no database migration,
  no GIS activation, no cold destructive acceptance.
- **Success criteria:** the batched regression is RED then GREEN; a re-drop triggers a fresh impact
  request, never auto-reopens stale UI, and the rehearsal requires symbol/footprint/pipe/drawer
  closure; all scoped and full gates pass three times where required.
- **Public interfaces:** no endpoint, schema, env-var, CLI, database, or WebSocket contract change.
- **Failure modes:** missing timestamps fall back conservatively to asset identity; late impact and
  detail responses remain token/AbortController guarded; incomplete recovery fails closed by
  timing out the rehearsal and producing no false pass.
- **Rollout/backout:** ordinary frontend/E2E change, no flag or migration; revert the PR to back out.
  Watch rehearsal failures, especially stale affected-pipe markers or missing fresh impact fetches.
- **Acceptance checks:** focused Vitest, full web tests/typecheck/lint/build, E2E TypeScript/list,
  Python evidence/harness guards as applicable, and `make demo-rehearsal` on the candidate runtime.

### Dependencies

Existing React/Vitest/Playwright stack and the running demo Compose services; no new dependency.

### Validation

Prove the regression locally, inspect exact wiring, run all relevant source gates, run the focused
and full suites three consecutive times, then execute the live rehearsal and inspect its archive.

### Wiring Verification

| Component | Entry Point | Registration Location | Schema/Table |
|---|---|---|---|
| Episode-keyed incident state | `OperationsTwinScreen()` render from `useTwinSocket()` frames | Existing `/operations` route/component import | None |
| Full rehearsal closure barrier | Gate A2 rehearsal test | `playwright.rehearsal.config.ts` `testDir: ./rehearsal` | None |
| Ordered incident measurement | `make demo-rehearsal` | `scripts/demo-rehearsal.sh` -> Playwright config | `demo-rehearsal/v1` unchanged |

Cross-language schema verification is not applicable: no DB or wire schema changes.

## Plan Draft B — Add server scenario/run identity to WebSocket frames

### Overview

Extend `TwinEvent`/WebSocket frames with a demo scenario run id, propagate it through the backend,
and use that id as the UI incident key. Reuse the same complete rehearsal barriers and ordering.

### Files to Change

Draft A files plus `api/app/models.py`, `api/app/demo.py`, WebSocket serialization/tests, frontend
frame types/parser tests, and cross-language contract fixtures.

### Implementation Steps

Follow the same RED-first test, then widen the wire contract, populate run identity on director
events, parse it client-side, key incidents by run id, and run backend plus frontend contract gates.

### Test Coverage

- `TwinEvent carries scenario run identity` — backend emits explicit episode id.
- `parseFrame accepts typed scenario run identity` — frontend preserves wire episode id.
- Draft A lifecycle and rehearsal tests — prove behavior and ordering.

### Decision Completeness

- **Goal/non-goals/success:** same behavior as Draft A, but with explicit server identity.
- **Public interfaces:** additive WebSocket event field and shared fixtures change.
- **Failure modes:** mixed-version clients/servers need a fallback; non-demo MQTT events have no run
  id. Fail closed in rehearsal on incomplete closure.
- **Rollout/backout:** deploy API and web together or maintain fallback; revert both on regression.
- **Acceptance:** backend tests/mypy/ruff plus all Draft A gates and live rehearsal.

### Dependencies, Validation, Wiring Verification

No new package. Verify `POST /api/demo/scenario` -> `TwinEvent` -> `TwinHub` -> WebSocket parser ->
`OperationsTwinScreen`; database tables remain unchanged.

## Comparative Analysis

Draft A is narrower, uses an already-monotonic event attribute, avoids a cross-language public
contract change, and directly closes the React batching bug. Draft B provides stronger explicit
domain identity but expands the risk surface and still needs fallback identity for ordinary MQTT
frames. Both require the rehearsal barriers. For this focused closure PR, Draft A has fewer moving
parts and a clearer backout while meeting the measurable behavior.

## Unified Execution Plan

Adopt Draft A. First pin the batched recovery/re-drop race with a failing component test. Then
derive an incident episode key from `asset_id + observed_at` and key impact fetches, active impact,
drawer ownership, and cleanup comparisons to it. Preserve asset id separately for topology/GIS.
Finally, make the rehearsal establish and measure complete closure, and order the human-visible
2.4 journey as footprint -> click -> drawer immediately while the item-3.3 critical timer runs
concurrently. No public interface, migration, flag, or deployment change is permitted.

### Unified TDD and Gate Order

1. Add batched RED test; run it and record the exact failure.
2. Implement episode identity; run focused GREEN and nearby impact tests.
3. Update rehearsal closure/order; run TypeScript/list validation.
4. Format and run web test/typecheck/lint/build plus relevant backend harness guards.
5. Verify runtime wiring and run the live rehearsal on the branch candidate.
6. Run reliability gates 3x, independent QCHECK, formal staged-tree `g-check`, remediate, and rerun.
7. Commit, push, create the PR, verify required checks/review state, admin-merge as authorized,
   fast-forward local `main`, and rerun exact merged-commit verification.

### Decision-Complete Checklist

- No open implementation decision remains.
- No public interface changes.
- Every behavior change has a defect-sensitive test or live rehearsal assertion.
- Validation commands are scoped and explicit.
- Wiring table covers both runtime changes.
- Backout is a normal PR revert; no migration or feature flag is involved.

## Implementation Summary — 2026-08-09 11:37 +07

### Goal

Close the same-asset incident-lifetime race and make the Gate A2 rehearsal respect complete,
ordered 2.4 incident boundaries.

### What Changed

- `web/src/screens/OperationsTwinScreen.tsx`: derives an incident episode from the active pressure
  frame (`asset_id + observed_at`) and keys impact fetch ownership, active impact, drawer ownership,
  and cleanup comparisons to that episode. Asset id remains separate for topology and GIS binding.
- `web/src/screens/OperationsTwinScreen.impact.test.tsx`: batches recovery and same-asset re-drop in
  one React update and requires the stale drawer/detail to close plus a fresh impact request.
- `e2e/rehearsal/rehearsal.spec.ts`: adds one complete closure predicate (normal P-2, no footprint,
  no drawer, no affected pipes), uses it before injection and for measured recovery, and runs the
  immediate footprint -> click -> 200-drawer journey concurrently with model-critical timing.
- `e2e/playwright.rehearsal.config.ts`: aligns the bounded-wait budget commentary with the new order.

### TDD Evidence

- RED test: `T7f (R12/R22): a batched same-asset recovery/re-drop starts a fresh closed incident`.
- RED command: `pnpm --dir web test -- OperationsTwinScreen.impact.test.tsx`.
- RED reason: the old `impact-drawer` remained mounted after React batched `RECOVER` and `REDROP`;
  Vitest reported `expected <div ...> to be null` at the drawer-closure assertion (10 passed,
  1 failed).
- GREEN command: `pnpm --dir web test -- OperationsTwinScreen.impact.test.tsx`.
- GREEN result: 11/11 tests passed.
- The rehearsal reordering is live-wiring hardening inside the existing Gate A2 Playwright test;
  it has no separate deterministic RED because the former ambient timing race was phase-dependent.

### Tests Run So Far

- `pnpm --dir web test -- OperationsTwinScreen.impact.test.tsx` — 11 passed.
- `pnpm --dir web typecheck` — passed.
- `pnpm --dir e2e exec tsc --noEmit` — passed.
- `CODEX_ALLOW_LARGE_OUTPUT=1 git diff --check` — passed.

### Wiring Verification

| Component | Production/live call site | Registration | Result |
|---|---|---|---|
| Episode-keyed impact lifecycle | `OperationsTwinScreen()` consumes `useTwinSocket()` state | Existing `/operations` screen route | Wired |
| Complete closure barrier | Live Gate A2 Playwright test | `playwright.rehearsal.config.ts` `./rehearsal` | Wired |
| Ordered judge journey | `make demo-rehearsal` | `scripts/demo-rehearsal.sh` | Wired |

### Behavior and Risk Notes

No public contract, endpoint, schema, flag, or migration changed. Missing pressure timestamps retain
the conservative asset-key fallback; production and demo server frames carry timestamps. Late async
impact/detail responses remain guarded by the existing request token and AbortController. Rehearsal
closure fails closed on any remaining symbol, footprint, pipe highlight, or drawer.

### Follow-ups / Known Gaps

Full gates, 3x reliability, live branch rehearsal, independent QCHECK, and formal staged-tree
`g-check` remain before commit.

## Gate and Runtime Evidence — 2026-08-09 11:49 +07

### Source Gates

- `pnpm --dir web test` — 77 files, 671 tests passed.
- `pnpm --dir web typecheck` — passed.
- `pnpm --dir web lint` — passed.
- `pnpm --dir web build` — passed, including GIS lazy-chunk verification.
- `pnpm --dir e2e exec tsc --noEmit` — passed.
- `pnpm --dir e2e exec playwright test --config playwright.rehearsal.config.ts --list` —
  9 tests enumerated (8 archive unit tests + 1 live rehearsal).
- `cd api && PYTHONPATH=..:../ml <venv>/python -m pytest` — 557 passed.
- `cd api && <venv>/ruff check . && <venv>/mypy .` — passed, 62 files typed.
- `cd simulator && PYTHONPATH=.. <venv>/python -m pytest && <venv>/ruff check . &&
  <venv>/mypy .` — 48 passed; lint/typecheck clean.
- `cd ml && <venv>/python -m pytest && <venv>/ruff check . && <venv>/mypy .` — 46 passed,
  4 expected skips; lint/typecheck clean.
- `CODEX_ALLOW_LARGE_OUTPUT=1 git diff --check` — passed.

An initial repo-root aggregate `pytest` invocation was invalid for this multi-root layout and failed
during collection with package-path collisions; the correct package-local invocations above all
passed. An intentionally over-broad `api`-configured Ruff scan of unchanged `scripts/` found two
pre-existing style findings (`map_ta_phut_customer_profile.py` E501 and `seed_db.py` I001). The
documented package gates and the entire intended diff are clean; neither unchanged script is part
of this PR.

### Reliability

`cd web && for run in 1 2 3; do pnpm exec vitest run --reporter=dot || exit; done` completed
three consecutive full-suite passes, each 77 files / 671 tests. No run failed.

### Live Runtime Evidence

- Rebuilt the Compose runtime from this worktree and ran `scripts/demo-preflight.sh` — `DEMO READY`;
  API, frontend, Timescale catalog, model provenance, scoring, 200-customer profile, impact routes,
  customer detail/readings, and impact footprint all passed.
- Ran the live `rehearsal.spec.ts` three consecutive times against the rebuilt candidate runtime.
  All archives reported `result: passed`, no timing breaches:
  - run 1: trigger 276 ms; drawer 81 ms; critical 4,212 ms; full recovery 10,340 ms.
  - run 2: trigger 274 ms; drawer 60 ms; critical 8,074 ms; full recovery 10,369 ms.
  - run 3: trigger 312 ms; drawer 76 ms; critical 7,903 ms; full recovery 10,389 ms.
- Archives are under `/tmp/pwa-incident-rehearsal.UaMjR0/`. They intentionally record
  `source.clean=false` because this is pre-commit working-tree evidence, not Gate A2 certification.
  Exact commit and merged-SHA certification still must run on clean trees.

### Wiring Reverification

- `/operations`: `web/src/routes/routes.tsx` imports `OperationsTwinScreen`; incident episode state
  is consumed directly inside that production screen.
- `make demo-rehearsal`: Makefile -> `scripts/demo-rehearsal.sh` ->
  `playwright.rehearsal.config.ts` -> live `rehearsal.spec.ts` closure/order helpers.
- No database, endpoint, env-var, or WebSocket schema was added or changed.

## Independent QCHECK Remediation — 2026-08-09 11:57 +07

### Finding and Disposition

- **HIGH (fixed):** `observed_at` is optional/equal timestamps are accepted by the socket reducer,
  so an episode key built from `asset_id + observed_at` could still collapse a batched recovery and
  re-drop. Replaced timestamp identity with a client-local monotonic accepted-frame revision.
- **MEDIUM (deferred, pre-existing/out of scope):** the rehearsal runner does not re-read HEAD after
  measurement to prove it stayed equal to the pre-run `REHEARSAL_SHA`. This provenance hardening
  predates and is independent of the requested incident-lifetime/order fix; no false claim is made
  here, and clean exact-SHA runs remain required after commit/merge.
- **LOW (accepted residual):** a deferred old impact response is not explicitly exercised by the new
  regression. The existing request token invalidates old callbacks before setting impact ownership;
  the new tests prove a fresh request occurs and stale drawer/detail cannot survive.

### Remediation Changes

- `web/src/features/twin/types.ts`: optional internal `SignalState.revision` (not wire data).
- `web/src/features/twin/useTwinSocket.ts`: increment the revision for every accepted health/signal
  frame; rejected out-of-order frames do not increment it.
- `web/src/features/twin/useTwinSocket.test.tsx`: direct reducer proof for equal/missing timestamps.
- `web/src/screens/OperationsTwinScreen.tsx`: incident identity is now `asset_id + pressure revision`.
- `web/src/screens/OperationsTwinScreen.impact.test.tsx`: parameterized equal-timestamp and
  missing-timestamp batched recovery/re-drop lifecycle cases.

### TDD Evidence

- RED command: `pnpm test -- OperationsTwinScreen.impact.test.tsx`.
- RED result: both equal-timestamp and missing-timestamp cases failed because the old drawer stayed
  mounted (`expected <div ...> to be null`), 10 passed / 2 failed.
- GREEN command: `pnpm test -- OperationsTwinScreen.impact.test.tsx useTwinSocket.test.tsx`.
- GREEN result: 26/26 focused tests passed.

### Re-gates

- Three consecutive full Vitest runs: 77 files / 673 tests passed each time.
- Web typecheck, lint, production build, GIS chunk verification, and E2E TypeScript passed.
- Rebuilt only the web runtime image and reran the live rehearsal three times; all passed:
  - 306 / 89 / 9,940 / 10,412 ms.
  - 299 / 60 / 7,661 / 10,371 ms.
  - 293 / 83 / 8,058 / 10,364 ms.
  (trigger / drawer / critical / complete recovery respectively.)
- Remediation archives: `/tmp/pwa-incident-rehearsal-qcheck.e0y4jc/`, intentionally dirty-tree
  pre-commit evidence only.

## Independent QCHECK Follow-up Remediation — 2026-08-09 12:04 +07

### Finding and Disposition

- **HIGH (fixed):** advancing the incident key on every accepted pressure frame made continuous
  warning/critical traffic look like a new incident, closing the drawer and refetching impact data
  during one sustained pressure drop. The accepted-frame revision described above is superseded by
  an incident-episode revision that advances only when an accepted signal crosses through
  `normal`. Continued warning/critical frames retain the same episode identity.
- The first QCHECK's equal/missing-timestamp recovery finding remains closed: reducer-owned episode
  transitions preserve `low -> normal -> low` even when timestamps are equal/missing and React
  batches both accepted frames into one render.

### TDD Evidence

- RED: `pnpm --dir web test -- OperationsTwinScreen.impact.test.tsx` — 12 passed / 3 failed;
  continued-low frames with newer, equal, and missing timestamps all removed the open drawer.
- GREEN: `pnpm --dir web test -- OperationsTwinScreen.impact.test.tsx useTwinSocket.test.tsx` —
  30/30 passed, including a direct reducer assertion that warning/critical frames stay in one
  episode and screen assertions that drawer/detail ownership and request count remain stable.

### Re-gates and Live Rehearsal

- Three consecutive full Vitest runs: 77 files / 677 tests passed each time.
- Web typecheck, lint, production build, GIS chunk verification, and E2E TypeScript passed.
- Rebuilt the Compose web image, reran `scripts/demo-preflight.sh` (`DEMO READY`), then completed
  three live candidate rehearsals with no timing breaches:
  - 311 / 94 / 6,610 / 10,357 ms.
  - 267 / 77 / 8,254 / 10,372 ms.
  - 269 / 59 / 8,252 / 10,386 ms.
  (trigger / drawer / critical / complete recovery respectively.)
- Archives: `/tmp/pwa-incident-rehearsal-final-{1,2,3}.json`; these intentionally record a dirty
  pre-commit tree. Clean commit-SHA and merged-SHA certification remain required.

## Independent QCHECK Final Remediation — 2026-08-09 12:13 +07

### Findings and Disposition

- **HIGH (fixed):** a batched `low -> spike/nodata -> low` sequence is also two incident episodes,
  but the normal-status-only counter retained stale drawer/detail state. The reducer now receives
  the current configured pressure-low band and advances the episode on every accepted crossing
  between pressure-drop and non-drop. The socket reads band refreshes through a ref without
  reconnecting its lifecycle.
- **MEDIUM test gap (fixed):** added the missing newer-timestamp normal boundary row. The complete
  batched matrix now covers normal, spike, and nodata boundaries with newer, equal, and missing
  timestamps.
- Independent QCHECK confirmed all prior HIGH findings closed and reported no remaining CRITICAL or
  HIGH findings.

### TDD and Gates

- RED: the six spike/nodata matrix rows failed with stale drawers still mounted (15 passed / 6
  failed). GREEN: focused screen/reducer suite passed 39/39 after band-aware episode boundaries;
  after the final normal/newer matrix row, focused passed 40/40.
- The first repeated full-suite attempt exposed the token-policy test matching the word
  `transition` in a source comment. Reworded the comment; the targeted token suite passed 49/49.
- Three consecutive full suites then passed at 77 files / 686 tests. After the test-only matrix
  completion, one final full suite passed at 77 files / 687 tests.
- Web typecheck, lint, production build, GIS chunk verification, E2E TypeScript, and
  `git diff --check` passed.
- Rebuilt the candidate runtime, reached `DEMO READY`, and passed three live rehearsals:
  - 297 / 83 / 2,761 / 10,287 ms.
  - 276 / 61 / 8,185 / 10,281 ms.
  - 281 / 57 / 8,420 / 10,319 ms.
  (trigger / drawer / critical / complete recovery respectively.)
- Archives: `/tmp/pwa-incident-rehearsal-boundary-{1,2,3}.json`, dirty-tree pre-commit evidence.

## Review (2026-08-09 12:13:36 +0700) - working-tree

### Reviewed
- Repo: `/Users/subhajlimanond/dev/worktrees/pwa-incident-lifetime-race.20260809`
- Branch: `fix/incident-lifetime-race`
- Scope: staged working tree against `b0141ead6df7dba2aac99cd48eeb2f7b405e8cde`
- Commands Run: staged status/name/stat/check and targeted diff/line inspection; focused Vitest;
  full Vitest repeated 3x plus final test-only rerun; web typecheck/lint/build; GIS chunk check;
  E2E TypeScript; package-local API/simulator/ML tests, lint, and typecheck; Compose preflight; live
  rehearsal repeated 3x after each material runtime remediation.

### Findings
CRITICAL
- No findings.

HIGH
- No findings. Independent QCHECK's accepted-frame, sustained-low, and spike/nodata boundary
  findings are all closed by the band-aware reducer and regression matrix.

MEDIUM
- No findings.

LOW
- No findings.

### Open Questions / Assumptions
- The rehearsal's existing provenance runner does not re-read HEAD after measurement. This is a
  pre-existing evidence-hardening opportunity, not a correctness defect in the incident lifecycle
  or ordering change; clean exact-SHA certification is still required before and after merge.
- Spike/nodata boundary behavior is proven with deterministic component and reducer tests; the
  scored live rehearsal intentionally exercises the documented normal recovery path.

### Recommended Tests / Validation
- Commit the reviewed tree, rerun `make demo-rehearsal` on the clean commit SHA, then repeat focused
  source and live rehearsal validation on the merged `origin/main` SHA.
- Verify hosted required-check state before the explicitly authorized admin merge; report absent
  checks separately from the clean local gates.

### Rollout Notes
- No API, database, WebSocket wire-schema, environment-variable, or feature-flag contract changes.
- Rebuild the web image before rehearsal. The existing Map Ta Phut customer flag remains required
  for the 200-customer drawer, and every artifact remains SIMULATED evidence.
