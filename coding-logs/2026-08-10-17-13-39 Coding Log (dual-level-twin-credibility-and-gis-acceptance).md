# Coding Log: dual-level twin credibility and GIS acceptance

- Started: 2026-08-10 17:13:39 +0700
- Branch: `feat/dual-level-twin`
- Baseline: `f918b4ea8e3897f3cb8b4d1c1480ec63b9182db9` (`origin/main`)
- Worktree: `/Users/subhajlimanond/dev/worktrees/pwa-dual-level-twin.20260810`
- Primary checkout preservation: `/Users/subhajlimanond/dev/pwa-bigdata-demo` remains untouched with its two pre-existing modified Coding Logs.
- Exploration note: Auggie semantic search exceeded the required two-second boundary. Planning therefore used direct inspection and exact-string searches across `CLAUDE.md`, the prior review at `coding-logs/2026-08-09-12-58-17 Coding Log (single-malformed-mqtt-amid-good-traffic).md`, `scripts/seed_db.py`, `api/app/{models,topology,gis}.py`, twin routes, `web/src/features/twin/`, `OperationsTwinScreen`, Playwright Topic 2/rehearsal suites, acceptance scripts, and evidence/runbook tests. Two independent `terra_support` read-only audits covered the logical schematic and GIS/evidence surfaces; neither changed files.

## Plan Draft A — three sequential, independently landable PRs

### Overview

Deliver the recommended dual-level experience in dependency order: first make the logical scoring surface self-explanatory, then add an explicit focus/full GIS scope contract with independent cameras, then add the dedicated GIS interaction/performance and presentation-rehearsal evidence gate. Land and verify each PR before beginning the next so exact-SHA evidence is never attributed to a moving candidate.

### Files to change

- PR A — logical credibility:
  - `api/app/models.py`, `api/app/topology.py`, `scripts/seed_db.py`: additive semantic node presentation and intentional P-2-centred simulated layout.
  - `api/tests/test_topology.py`: node semantics, complete process vocabulary, and updated seed contract.
  - `web/src/features/twin/types.ts`, `twin.config.ts`: mirror the additive node contract and camera/animation settings.
  - `web/src/features/twin/ProcessNode.tsx` (new), `DeviceSymbol.tsx`, `PipeEdge.tsx`, `ProcessSchematic.tsx`: labelled intake/tank/service zones, equipment-kind labels, arrows/flow cue, accessible pipe contrast, pipe hover/focus/selection details, content fit, and stable camera state.
  - `web/src/features/twin/schematic.test.tsx`, `web/src/screens/OperationsTwinScreen*.test.tsx`, `e2e/tests/topic2-twin.spec.ts`: contract, interaction, accessibility, and visual-runtime assertions.
- PR B — GIS scope/camera:
  - `web/src/features/twin/GisScopeSwitcher.tsx` (new), `types.ts`, `gisAdapter.ts`, `gis.config.ts`: scope labels/counts and reusable camera snapshot/bounds helpers.
  - `web/src/screens/OperationsTwinScreen.tsx`: focus-first load, lazy full load, scope error/retry state, P-2 selection, and camera cache ownership.
  - `web/src/features/twin/GisNetworkView.tsx`: scope-aware expected counts, camera restore/capture, reset/fit control, and in-place socket-driven overlays.
  - matching unit/integration tests and `e2e/tests/topic2-gis.spec.ts`: 19/9,273 selectors, lazy request order, independent camera restoration, source/render counts, and no live-update remount.
- PR C — browser acceptance and evidence:
  - `e2e/playwright.gis-acceptance.config.ts` (new), `e2e/acceptance/topic2-gis-interaction.spec.ts` (new): trace/video-on-success evidence run for wheel zoom, drag pan, limits, reset/fit, 20 cycles, target resolutions, incident/recovery while moved, camera/map stability, blank-canvas/console/WebGL checks, counts, and performance budgets.
  - `scripts/demo-gis-acceptance.sh` (new), `Makefile`, `api/tests/test_acceptance_harness.py`: external evidence directory, exact clean merged SHA, approved GIS activation, presentation-budget inputs, artifact manifest/checksums, and fail-closed harness tests.
  - `e2e/rehearsal/rehearsal.spec.ts`, `e2e/lib/rehearsal.ts`, archive tests: explicit Rayong overview to Map Ta Phut/P-2 incident journey with camera stability where GIS is enabled, without weakening the existing core rehearsal.
  - `docs/demo-runbook.md`, `docs/demo-coverage.md`, `docs/item-1.3-devtools-evidence.md`, `api/tests/test_evidence_docs.py`: exact evidence order, hostile second-operator record, primary-TOR signoff record, and honest remaining gates.

### Implementation steps

For every slice: add the smallest test, run it and confirm RED for the missing behavior, lock assertions, implement minimum GREEN, refactor only while green, run scoped formatter/lint/typecheck/tests, and verify runtime call sites before the next slice.

1. PR A tests first:
   - Add `test_load_topology_exposes_process_node_semantics` and seed-layout assertions.
   - Add `renders labelled process nodes and equipment kinds`, `renders simulated direction arrows and reduced-motion-safe flow cue`, `pipe hover focus and selection expose details`, `camera fit/reset persists across status rerenders`, and `P-2 starts selected and centred`.
   - Confirm failures are missing fields/elements/interaction, not fixture or import failures.
   - Add semantic node presentation in the API with a generic `junction` fallback for operator-added nodes; label all direction as simulated process flow, never hydraulic truth.
   - Render semantic nodes and stronger pipes; preserve affected-pipe drawer behavior; select P-2 initially and keep camera state independent of socket updates.
2. PR B tests first:
   - Add `focus scope loads before full scope`, `overview request is lazy`, `selector exposes 19 and 9273 counts`, `scope cameras restore independently`, `reset fits active scope`, and `WebSocket highlight/recovery does not recreate map or jump camera`.
   - Keep focus network available while full loads or fails; fail closed with a scope-specific error and allow returning to focus.
   - Cache camera snapshots by `GisScope`; remount only on deliberate scope switches if necessary, never on telemetry/incident props; restore the cached camera on return and otherwise fit manifest bounds.
   - Show visible source/rendered counts and provenance beside the selector; explicitly state that geometry proximity does not prove hydraulic connectivity.
3. PR C tests first:
   - Add harness refusal tests for dirty/non-main source, internal evidence paths, dark/unapproved GIS, missing trace/video, missing counts, performance breaches, and source drift.
   - Add browser acceptance assertions for wheel and drag input, min/max bounds, fit/reset, 20 cycles, 1280×720 and 1920×1080 resize, pressure drop/recovery while moved, stable camera and canvas identity, zero console/page/WebGL failures, exact 19/9,273 counts, warm useful render <2,000 ms, no interaction long task >100 ms, and p95 input-to-next-paint <50 ms.
   - Record successful trace, video, JSON metrics, source metadata, and SHA-256 hashes outside the worktree. Budgets describe only the actual presentation laptop/browser measured by that run.
   - Extend the presentation journey without reclassifying optional GIS proof as core Gate A2 evidence while GIS is dark.
4. Lifecycle each PR: full relevant gates, affected scope three times, independent QCHECK, formal `g-check`, commit, push, PR, required checks, merge, local-main landing, exact merged-SHA post-merge verification.
5. After final source merge: rebuild the exact SHA; use literal Chrome DevTools to capture item 1.3; run external `demo-acceptance-3x`; run core rehearsal and GIS presentation acceptance; conduct the signed hostile second-operator rehearsal; obtain/hash and bilingual-sign off the primary TOR. No substitute is accepted for any unavailable external actor or artifact.

### Test coverage

- `test_load_topology_exposes_process_node_semantics` — returns labelled intake tank zones and fallback.
- `test_seed_centres_p2_in_process_layout` — P-2 occupies intentional incident focal position.
- `renders labelled process nodes and equipment kinds` — explains complete simulated process without narration.
- `renders simulated arrows and flow cue` — direction visible without hydraulic-real claim.
- `pipe hover focus and selection expose details` — mouse keyboard and persistent inspection work.
- `camera survives status and incident rerenders` — live updates never reset logical viewport.
- `focus loads before overview` — 19-pipe useful view is first payload.
- `overview is lazy and reports 9273` — full payload waits for explicit selection.
- `restores independent scope cameras` — overview and focus navigation do not collide.
- `incident updates preserve map identity and camera` — WebSocket overlays mutate in place.
- `GIS interaction acceptance records twenty cycles` — repeated wheel and drag stay usable.
- `GIS resize and recovery retain canvas` — target resolutions and recovery stay stable.
- `GIS performance manifest fails budget breaches` — long-task and INP-like p95 fail closed.
- existing item-1.3 verifier tests — literal HAR remains sanitized exact-SHA evidence.
- existing rehearsal archive tests — timing/source/evidence breaches remain durable failures.

### Decision completeness

- Goal: a deliberate logical scoring view plus provenance-honest Rayong/focus GIS context, with measurable presentation interaction evidence and the exact incident journey.
- Non-goals: replacing the logical view; inferring hydraulic connectivity/direction/customer mapping from shapefile proximity; turning simulated values real; enabling unapproved GIS; weakening cold-reset authorization; substituting automation for literal DevTools, a human second operator, or original TOR authority.
- Success criteria:
  - Logical normal state visibly names intake, P-2 pump, tank, V-9 valve, both service zones, DMA/pipe details, direction, and SIMULATED meaning; P-2 is initially selected/focal.
  - GIS shows `Map Ta Phut focus · 19 pipes` first and only fetches `Rayong overview · 9,273 pipes` after selection; each scope restores its own camera.
  - Live drop highlights bound pipe and dashed low-pressure footprint, exposes exactly 200 simulated customers, and recovery clears incident state without camera reset.
  - Dedicated browser evidence meets every interaction/count/error/budget predicate on the presentation laptop with trace/video.
  - Each source PR is merged and exact-SHA verified; external gates are complete only with their required artifacts/actors.
- Public interfaces:
  - Additive `/api/twin/topology` node fields `kind` and `label`; no DB migration.
  - Existing `/api/twin/gis/network?scope=map-ta-phut|full` is reused; no new API route or env flag.
  - New make target `demo-gis-acceptance`; evidence/budget environment names will be fixed in PR C tests before implementation.
- Edge cases/failure modes:
  - Unknown node id: render generic junction with id; fail open visually but never invent semantics.
  - Reduced motion: keep direction arrow/static dash, disable travel animation.
  - Full GIS fetch failure: preserve focus data/camera, show explicit error, never fake overview.
  - Invalid/mismatched approved bundle: existing API 503 fail closed.
  - Map error/blank/count mismatch/performance breach: acceptance fails closed and retains diagnostics.
  - Socket update/reconnect: overlays/state update in place; camera remains operator-owned.
  - Source SHA/worktree/remote changes during evidence: harness verdict invalid.
- Rollout/backout:
  - Three additive PRs, no migration. Revert the affected PR to back out; GIS remains permission-gated and dark by default.
  - Monitor test failures, console/WebGL events, source/render count mismatches, useful-render duration, long tasks, and input-to-next-paint samples.
- Acceptance commands:
  - PR A/B frontend: `cd web && pnpm test`, `pnpm lint`, `pnpm typecheck`, `pnpm build`, plus relevant Vitest files three times.
  - Backend when topology changes: `cd api && pytest`, repo Ruff and mypy commands from `CLAUDE.md`, with focused topology scope three times.
  - Browser/core: `make demo-e2e`; exact merged SHA only: external `EVIDENCE_DIR=... make demo-acceptance-3x` and `make demo-rehearsal` with literal item-1.3 manifest.
  - GIS: approved activation plus `EVIDENCE_DIR=... make demo-gis-acceptance`; expected trace/video/metrics/checksum manifest and all predicates green.

### Dependencies

- Existing approved Rayong source and bundle digests plus locally rebuilt 9,273/19 bundle for enabled GIS runs.
- A controllable clean-profile Google Chrome session for literal DevTools screenshots/HAR.
- The actual presentation laptop for performance claims.
- A non-developer second operator and hostile observer for signed rehearsal.
- The authenticated original TOR/annex and bilingual reviewer for authoritative signoff.
- Fresh explicit authorization remains required for any true-cold volume reset.

### Validation and wiring verification

| Component | Entry point | Registration location | Schema/contract |
|---|---|---|---|
| Semantic `TwinNode` | `GET /api/twin/topology` | existing `api/app/routes/twin.py:twin_topology` | additive Pydantic/TypeScript `kind`,`label`; derived from simulated node id, no DB change |
| Logical process nodes/arrows/details | `/operations` logical tab | `OperationsTwinScreen` imports `ProcessSchematic`; it imports node/pipe/device components | `TwinTopology` response; all direction visibly SIMULATED |
| Initial P-2 selection/camera | `/operations` topology load | `OperationsTwinScreen` selection and `ProcessSchematic` camera props/state | exact `asset_id=P-2`, generic fallback if absent |
| GIS scope selector | `/operations` GIS tab | `GisViewSection` renders selector and active map | manifest datasets `map-ta-phut=19`, `full=9273` |
| Focus/full lazy loader | scope selection event | `OperationsTwinScreen` calls existing `fetchGisNetwork(scope)` | existing route query enum `map-ta-phut|full` |
| Per-scope camera cache | MapLibre move/zoom and scope switch | `GisViewSection`/`GisNetworkView` props and cleanup | `center,zoom,bearing,pitch`; no persistence outside page session |
| GIS browser acceptance | `make demo-gis-acceptance` | Makefile -> shell harness -> dedicated Playwright config | external evidence manifest with SHA, counts, metrics, trace/video hashes |
| Topic 2 presentation journey | dedicated GIS acceptance/rehearsal spec | existing scenario API + Operations screen | real geometry; simulated binding/incident/customers; never proximity connectivity |
| Item 1.3 proof | literal Chrome DevTools capture | existing verifier + rehearsal manifest input | exact GET/200/fields/Server-Timing/mean/redaction hashes |
| Hostile/TOR records | runbook operator procedure | external evidence directory, not runtime registration | signed/checksummed record plus authenticated TOR digest |

No database migration or cross-language table change is planned. The only cross-language public model change is the additive topology-node presentation contract; Python response and TypeScript consumer tests must fail together before GREEN.

## Plan Draft B — one integrated source PR plus a single external certification run

### Overview

Implement logical semantics, GIS scoping/cameras, and browser-performance evidence in one branch so the final UX is reviewed as one surface. Run all exact-SHA evidence after the single merge.

### Files to change

The union of Draft A's PR A/B/C files in one PR, with one Coding Log and one formal review.

### Implementation steps

Use the same test-first slice order, but defer integration gates and browser evidence until every source layer is present. Keep external capture/rehearsal after merge.

### Test coverage

Use the same named tests as Draft A, executed together before one formal review.

### Decision completeness

- Goal/non-goals/public contracts/failure behavior remain identical to Draft A.
- Advantage: one candidate SHA and fewer merge/rebase transitions.
- Cost: a large frontend/backend/evidence diff, harder finding isolation, longer time before any improvement lands, and one failure invalidates all source delivery.
- Rollout/backout: a single revert affects logical scoring improvements as well as optional GIS evidence.

### Dependencies, validation, wiring

Same as Draft A; all rows land simultaneously. This is technically coherent but weaker operationally because the dark/default logical improvement is coupled to approved-GIS acceptance work.

## Comparative analysis

- Draft A isolates the high-value scoring surface, respects the existing dark GIS boundary, makes review evidence easier to reason about, and allows exact-SHA verification after each dependency. Its cost is three PR lifecycles and several candidate SHAs before final certification.
- Draft B reduces integration churn and produces one final SHA sooner, but concentrates API, SVG, MapLibre lifecycle, Playwright evidence, shell provenance, and documentation risk in one review. A GIS-only problem can delay the logical improvement.
- Both preserve logical/GIS truth boundaries, reuse the existing full/focus API, add no migration, fail closed on GIS/evidence integrity, and keep external human/artifact gates honest.

## Unified Execution Plan

Adopt Draft A's three sequential PRs and Draft B's shared final-candidate certification discipline.

1. Land PR A for logical credibility using the exact RED/GREEN and gate contract above.
2. Refresh `origin/main`, create PR B only from PR A's verified merged SHA, then implement focus/full scopes and independent cameras.
3. Refresh again and land PR C for the dedicated GIS performance/evidence harness and complete Topic 2 presentation journey.
4. On final merged SHA, run full relevant gates and affected suites three times, then execute source-independent evidence in strict order:
   1. exact-SHA rebuild/preflight;
   2. literal clean Chrome item-1.3 capture and verifier;
   3. external warm acceptance three consecutive times;
   4. core rehearsal with the item-1.3 manifest;
   5. approved GIS interaction/performance acceptance on the presentation laptop;
   6. signed hostile second-operator rehearsal;
   7. original TOR acquisition, hash, bilingual row-by-row signoff.
5. Never call the work “glitch-free,” Gate A2 certified, hostile-rehearsed, or TOR-authorized until the corresponding current-SHA artifact exists. If an external dependency is unavailable, finish all source-deliverable work and report that exact blocker without substituting a weaker proof.

### Decision-complete checklist

- [x] Goal, non-goals, measurable success criteria locked.
- [x] Additive API and new make/evidence interfaces identified.
- [x] Each behavior has a named failing test.
- [x] Validation commands and three-run stability gate specified.
- [x] Runtime wiring covers every new component and external evidence entry point.
- [x] Dark-by-default rollout, backout, monitoring, and fail-closed behavior specified.
- [x] External actors/artifacts distinguished from implementable source work.

## Work unit (2026-08-10 17:24 +0700) — PR A logical credibility RED/GREEN

### Goal and changes

- Added additive `TwinNode.kind`/`label` semantics, with explicit SIMULATED intake/tank/service-zone presentation and an honest generic-junction fallback for unknown operator nodes.
- Moved the seed-owned P-2 schematic coordinate to `(500, 200)` and arranged the remaining generated process line around that incident focal point. This changes only schematic coordinates, never GIS geometry.
- Added `ProcessNode`, bilingual equipment-kind labels, topology-derived 2:1 content fit, stronger non-incident pipe contrast, arrowheads, a reduced-motion-safe simulated flow cue, and hover/focus/selection pipe details.
- Preserved affected-pipe click/keyboard drawer behavior while making every pipe inspectable.
- Selected P-2 (or the first pump/device fallback) when topology first loads, while preserving a still-valid operator selection across resyncs.

### RED evidence

- Backend: `cd api && pytest -q tests/test_topology_presentation.py` -> 2 failed for the intended reasons: `TwinNode` had no `kind`, and P-2 x was `240.0` instead of `500.0`.
- Frontend first attempt was not accepted as RED because the fresh worktree lacked `node_modules`; restored exactly with `pnpm install --frozen-lockfile`.
- Frontend behavioral RED: `cd web && pnpm test -- src/features/twin/ProcessSchematic.credibility.test.tsx src/screens/OperationsTwinScreen.credibility.test.tsx` -> 5 failed for missing process labels, arrow/flow cue, inspectable pipe control/details, topology-derived viewBox, and automatic P-2 selection.

### GREEN and fast gates

- `cd api && pytest -q tests/test_topology_presentation.py` -> 2 passed.
- `cd web && pnpm test -- src/features/twin/ProcessSchematic.credibility.test.tsx src/screens/OperationsTwinScreen.credibility.test.tsx src/features/twin/schematic.test.tsx` -> 13 passed.
- `cd web && pnpm typecheck` -> passed.
- `cd web && pnpm lint` -> passed.

### Wiring evidence and risks

| Component | Non-test call site | Registration/config load | Schema/contract match |
|---|---|---|---|
| `TwinNode.kind/label` | `api/app/topology.py:load_topology()` | existing `/api/twin/topology` route | Pydantic and TypeScript fields match; no DB migration |
| `ProcessNode` | `ProcessSchematic` node map | existing `OperationsTwinScreen` logical tab | consumes every topology node; skips device-owned nodes |
| Arrow/flow/pipe details | `ProcessSchematic` pipe map | existing `PipeEdge` import | pipe id/from/to/DMA from `TwinTopology`; direction visibly SIMULATED |
| P-2 initial selection | topology fetch continuation | `OperationsTwinScreen` mount/resync effect | exact asset id, then pump/device fallback |

- Fail-open visual fallback is limited to unknown node presentation: it renders as a labelled generic junction. The API never guesses intake/tank/zone semantics.
- GIS geometry, binding, and hydraulic truth remain unchanged. The caption explicitly says logical arrows are simulated process order and not GIS-derived hydraulic connectivity.

## Independent QCHECK and remediation (2026-08-10 17:32 +0700)

The delegated read-only QCHECK reported one HIGH and two MEDIUM findings; all were accepted.

- HIGH: `pipe_id` is non-unique, but selection stored only that id. RED: a two-edge `DUP` test selected both controls and could resolve the wrong from/to/DMA. Fix: selection now uses the complete `(pipe_id, from_node, to_node)` edge identity. GREEN: exactly one pressed edge and correct `src → dupB · DMA-B` details.
- MEDIUM: topology-derived `fitted` changed on resync but the viewBox state used only the mount value. The strengthened same-mount rerender assertion required the camera x to move by the topology's +2,000 translation while retaining the zoomed width. Fix: camera state is now only a normalized zoom scale over the latest fit, so geometry refreshes refit without losing operator zoom and status-only updates do not move the camera.
- MEDIUM: 40 units of point padding did not include the seeded service-zone glyph/text extents. RED: the fitted left/right edges were `40/980`, clipping the right-most symbol. Fix: conservative fit padding is 110 units. GREEN: fitted edges include at least `-30..1050` for the seeded presentation.

Remediation focused command: `cd web && pnpm test -- src/features/twin/ProcessSchematic.credibility.test.tsx src/features/twin/schematic.test.tsx src/screens/OperationsTwinScreen.credibility.test.tsx src/screens/OperationsTwinScreen.gis.test.tsx src/screens/OperationsTwinScreen.test.tsx` -> 42 passed.

## Review (2026-08-10 17:33:18 +0700) - working-tree

### Reviewed

- Repo: `/Users/subhajlimanond/dev/worktrees/pwa-dual-level-twin.20260810`
- Branch: `feat/dual-level-twin`
- Scope: staged working tree against `f918b4ea8e3897f3cb8b4d1c1480ec63b9182db9`
- Commands Run: staged name/stat and targeted patch inspection; exact identifier/wiring searches; `git diff --staged --check`; backend focused/full pytest; Ruff; per-project mypy; frontend focused/full Vitest; ESLint; TypeScript; production build/chunk verification; three consecutive affected-scope runs.

### Findings

CRITICAL

- None.

HIGH

- None. Independent QCHECK's duplicate-edge identity finding was remediated and regression-tested before this formal review.

MEDIUM

- None. Independent QCHECK's topology-refresh camera and landmark-clipping findings were remediated and regression-tested before this formal review.

LOW

- None. Removed the obsolete fixed `TWIN_CONFIG.viewBox`, corrected stale interaction comments, and encoded the edge primary key as a JSON tuple to avoid delimiter collisions.

### Open Questions / Assumptions

- This PR deliberately covers only the first unified-plan delivery boundary: logical-schematic credibility. The explicit 19/9,273 GIS selector, per-scope cameras, and browser performance harness remain later sequential PRs.
- Direction arrows describe the generated SIMULATED process order. They are not evidence of GIS proximity, surveyed connectivity, or authoritative hydraulic direction.
- A current browser screenshot is still required after the merged candidate is rebuilt; jsdom and build gates cannot certify projector readability.

### Recommended Tests / Validation

- Completed: API `620 passed`; frontend `694 passed`; build/lint/typecheck/Ruff/api-mypy/simulator-mypy/ml-mypy all green.
- Completed: backend presentation scope 3x (`2 passed` each) and final frontend affected scope 3x (`42 passed` each); a final post-cleanup focused check also passed `14/14`.
- Post-merge: reseed/rebuild exact SHA, verify `/api/twin/topology` node semantics and visually inspect `/operations` at presentation resolutions.

### Rollout Notes

- No migration and no GIS activation change. Existing seed execution updates the seed-owned pipe and device schematic coordinates in place.
- Backout is a normal PR revert. Unknown/operator-added nodes remain visible as generic labelled junctions rather than being hidden or assigned invented semantics.
- Do not call this PR “glitch-free” or Gate A2 evidence; those claims require the later browser-performance and exact-SHA evidence gates.

### Formal disposition

- PASS. No findings block commit or the normal PR lifecycle.

## Native presentation-browser identity hardening (2026-08-10 19:49 +0700)

### Goal and context

- Completion audit of exact main `d4d8003acc1e0a82e1a3c9604a7e75a94449c92d` found that the
  GIS archive was captured on the Mac presentation laptop but Playwright's `Desktop Chrome`
  device preset emitted a Windows user agent beside `navigator.platform=MacIntel`.
- Auggie was bounded to two seconds and timed out. Direct inspection covered the dedicated GIS
  Playwright config, browser environment capture, archive evaluator, wrapper contract tests, and
  the runbook. This slice changes only the GIS acceptance evidence path.

### RED/GREEN contracts

- RED 1:
  `pytest -q api/tests/test_gis_acceptance_harness.py::test_gis_acceptance_uses_native_browser_identity`
  failed because the config spread `devices["Desktop Chrome"]`.
- GREEN 1: the GIS project now uses native Chromium identity with an explicit 1280x720 viewport;
  the contract rejects the device preset, device import, and explicit `userAgent` override.
- RED 2: the focused archive test `browser user agent cannot contradict the presentation platform`
  failed because Windows-UA/Mac-platform evidence passed.
- GREEN 2: the evaluator maps Mac, Windows, and Linux identity tokens and emits a named breach for
  contradictory operating systems.
- QCHECK MEDIUM accepted. RED 3, `browser and platform operating systems must both be recognized`,
  failed because unknown/synthetic strings returned `null` and passed. GREEN 3 requires both sides
  to be recognized and retains accepted Mac/Windows/Linux fixtures.
- QCHECK LOW was strengthened with the no-`userAgent` source guard. The real GIS journey already
  collects `navigator.userAgent` and `navigator.platform` under this config and builds the
  fail-closed archive; the required exact-SHA live post-merge gate remains the resolved-browser
  proof.

### Wiring and gates

| Component | Non-test call site | Registration/config load | Contract evidence |
|---|---|---|---|
| Native GIS browser project | `scripts/demo-gis-acceptance.sh` | `e2e/playwright.gis-acceptance.config.ts` | config discovery lists the live Topic 2 spec |
| Browser identity capture | GIS spec finalizer | `browserEnvironment(page)` | reads native navigator fields into archive input |
| Identity evaluator | `buildGisAcceptanceArchive` | `evaluateGisAcceptance` | rejects unknown or contradictory OS identities |

- Relevant final gate: Python harness/evidence tests `25 passed`; GIS archive evaluator `7 passed`;
  Ruff, e2e TypeScript, Playwright discovery (`8 tests`), and `git diff --check` passed.
- Final affected scope passed three consecutive runs: harness `11/11` and archive evaluator `7/7`
  each run.
- Independent QCHECK round 1 reported one MEDIUM unknown-identity bypass and one LOW resolved-config
  coverage gap. Both were accepted and remediated as described above. Independent round 2 found no
  remaining blocker; browser-reported consistency is not physical-host cryptographic attestation,
  so the post-merge live GIS gate remains mandatory. Formal g-check passed with no findings.

### Risk and follow-up

- No application runtime, GIS data, API, schema, dependency, or default activation change.
- The earlier d4 GIS archive remains truthful about its recorded fields but is superseded for
  presentation-machine identity by the required post-merge native-identity run.
- Literal item 1.3 DevTools, its bound scripted rehearsal, hostile human rehearsal, accountable TOR
  reviewer, and procurement-owner countersignature remain external gates; this slice does not
  relabel any of them complete.

## Review (2026-08-10 19:50:33 +0700) - working-tree

### Reviewed

- Repo: `/Users/subhajlimanond/dev/worktrees/pwa-native-gis-identity.20260810`
- Branch: `fix/gis-native-browser-identity`
- Scope: staged working tree against `d4d8003acc1e0a82e1a3c9604a7e75a94449c92d`.
- Commands Run: staged name/stat/whitespace inspection; bounded file-level patch review; exact
  identity/config wiring search; Python harness/evidence tests; Ruff; e2e TypeScript; Playwright
  archive evaluator and discovery; three consecutive affected-scope runs; two independent QCHECK
  rounds.

### Findings

CRITICAL

- None.

HIGH

- None.

MEDIUM

- None. The round-1 unknown-identity bypass now fails closed and has Mac, Windows, Linux, and
  unknown-string coverage.

LOW

- None. Textual configuration guards are corroboration; the post-merge live GIS spec is the
  resolved-browser proof because it captures the navigator fields and invokes the same evaluator.

### Open Questions / Assumptions

- Browser-reported native identity is not cryptographic physical-host attestation. The new archive
  proves internally consistent, recognized OS reporting on the machine where the gate executes.
- A merged source SHA invalidates the earlier d4 external evidence for certification, so both the
  GIS gate and warm three-run acceptance must be refreshed after merge.

### Recommended Tests / Validation

- Completed: relevant Python `25 passed`; GIS evaluator `7 passed`; Ruff, TypeScript, config
  discovery, and staged whitespace passed.
- Completed: final affected scope three consecutive times (`11/11` harness and `7/7` evaluator).
- Post-merge: run the approved GIS acceptance on the actual presentation laptop and verify the
  archive records a macOS user agent with `MacIntel`, then refresh warm acceptance three times.

### Rollout Notes

- No application behavior, API, database, GIS bundle, dependency, or activation-default change.
- Backout is a normal PR revert. The evaluator deliberately invalidates unknown or contradictory
  browser/platform identities rather than silently accepting ambiguous presentation evidence.

### Formal disposition

- PASS. No findings block commit or the normal PR lifecycle.

## Original TOR acquisition and authoritative reconciliation (2026-08-10 19:12 +0700)

### Goal and source identity

- The earlier repository-wide search was too narrow: the original TOR was found under the normal
  Downloads tree in announcement-numbered directories for `69069355199`.
- Primary binary: `TOR.pdf`, 33 pages, SHA-256
  `66435601337aa0dbda64b8addf255e950caf33ddc7da00809e9311f10789a3df`. Two independently named
  source copies have the same digest. Pages 1 and 31-33 were rendered and visually inspected.
- The scan shows PWA identity, exact project title, and committee wet signatures. `pdfsig` reports
  no embedded cryptographic signature, so engineering reconciliation does not claim legal
  authenticity or procurement-owner approval.
- A byte-identical controlled copy, technical sign-off form, and verified `SHA256SUMS` are retained
  outside the repository under
  `/Users/subhajlimanond/dev/evidence/pwa-bigdata-demo/tor-69069355199/`.

### RED/GREEN documentation contract

- Auggie could not be called with the required real two-second bound, so direct inspection covered
  `POC_SPEC.md`, `docs/demo-coverage.md`, the runbook/evidence truth tests, and historical claims.
- RED: `pytest -q tests/test_evidence_docs.py::test_original_tor_provenance_and_appendix_13_constraints_are_recorded`
  failed because `docs/tor-authoritative-reconciliation.md` did not exist.
- GREEN: the same test passes after adding the provenance/reconciliation record, linking it from
  `POC_SPEC.md`, and correcting readiness claims in `docs/demo-coverage.md`.
- Appendix 13 constraints from the retained scan now pinned: 20% price/80% technical, floor 70,
  35/35/30 points,
  item 1.4 explicit 10/5/0 partial credit, item 1.3 Network Monitor or DevTools mean <=500 ms,
  90 minutes split 20+20+20+30, vote >=2/3, and committee source-inspection authority.

### Material risk correction

- Appendix 13 permits a simulated MQTT broker for item 1.1 but separately requires item 2.3 SEC
  to be calculated from real data. Current pump power/flow telemetry is explicitly
  `SIMULATED`/`source='DEMO'`; the math and transition are implemented, but literal 2.3 data
  authority is not proven. `POC_SPEC.md` and the coverage row now state that boundary.
- Item 1.3 is also moved from an unqualified done marker to partial evidence status until the
  literal exact-current-SHA browser pack exists.

### Gates

- New focused RED then GREEN passed.
- Full evidence-truth file: `14 passed`; final affected scope passed three consecutive runs
  (`14/14` each).
- Ruff and `git diff --check`: passed.
- Independent QCHECK found one HIGH and two MEDIUM evidence-integrity issues. All were accepted and
  remediated: the repository no longer calls the locally retained scan authoritative; visual
  signature claims are limited to the four rendered pages; and the evidence test now asserts the
  numeric rules, negative authenticity boundary, and partial item 1.3/2.3 coverage rows.
- Post-remediation affected scope passed three consecutive runs (`14/14` each); Ruff and
  `git diff --check` passed. Formal g-check, PR/merge, and exact-SHA verification remain required.

## Review (2026-08-10 19:31 +0700) - working-tree

### Reviewed

- Repo: `/Users/subhajlimanond/dev/worktrees/pwa-tor-signoff.20260810`
- Branch: `docs/tor-authoritative-signoff`
- Scope: staged working tree against `438e6854a2798478f960e3e18ba3c72939804d2f`.
- Commands Run: staged name/stat/whitespace checks; bounded documentation and evidence-contract
  patch inspection; independent QCHECK; focused evidence tests; Ruff; full API pytest; three
  consecutive affected-scope runs; negative authority-claim search.

### Findings

CRITICAL

- None.

HIGH

- None. QCHECK's authoritative-origin overclaim was removed and locked out by a negative assertion.

MEDIUM

- None. Visual signature claims are limited to pages 1 and 31-33, and the evidence contract now
  asserts the rubric numbers plus partial item 1.3/2.3 dispositions.

LOW

- None.

### Open Questions / Assumptions

- The two local source files have identical bytes, but official-portal origin and legal authenticity
  remain unproven until an authorized procurement owner compares its controlled copy to the digest.
- Item 2.3 remains partial because current pump power and flow inputs are simulated; the retained
  scan's real-data wording cannot be satisfied by a correct calculation over simulated telemetry.
- Literal item 1.3 DevTools evidence, hostile second-operator acknowledgment, and committee sign-off
  remain external human/browser gates and are not manufactured by this documentation PR.

### Recommended Tests / Validation

- Completed: full API suite `631 passed`; evidence-truth file `14 passed`; final affected scope three
  times (`14/14` each); Ruff and staged whitespace checks passed.
- Post-merge: rerun exact-current-SHA GIS acceptance and the standard external acceptance three
  times because even a documentation-only candidate changes the evidence-bound SHA.

### Rollout Notes

- No runtime, dependency, migration, configuration, or activation change.
- Backout is a normal documentation/test commit revert; the externally retained PDF is not published
  or modified by this repository lifecycle.
- Do not call this legal TOR sign-off, literal item 1.3 acceptance, hostile rehearsal, or Gate A2
  certification.

### Formal disposition

- PASS. No findings block commit or the normal PR lifecycle.

## Review (2026-08-10 18:51 +0700) - working-tree

### Reviewed

- Repo: `/Users/subhajlimanond/dev/worktrees/pwa-gis-browser-acceptance.20260810`
- Branch: `feat/gis-browser-acceptance`
- Scope: staged working tree against `d4da364a764755085691d23c7e6423e7f90611c1`.
- Commands run: staged name/stat/whitespace checks; bounded production, harness, evaluator,
  browser-spec, and runbook patch inspection; two independent QCHECK rounds; full frontend/API
  suites; lint/type/build/mypy/Ruff; harness/evaluator/E2E type checks; affected scope 3×; and
  repeated real GIS-enabled Chromium runs with retained trace/video archives.

### Findings

CRITICAL

- None.

HIGH

- None. Ambient browser and evidence-tool trust findings were remediated by fixed Node,
  repository-locked Playwright CLI, fixed `/usr/bin/python3`, recorded hashes, and PATH-forgery
  regressions.

MEDIUM

- None. The count contract now distinguishes source-loaded GeoJSON payload rows from MapLibre
  rendering; a source-generation guard prevents stale focus frames from certifying full scope.

LOW

- None. Both camera restorations, late `moveend` attribution, missing trace/video invalidation,
  and recomputed external checksums have explicit regression coverage.

### Open Questions / Assumptions

- `full_rendered` is the exact distinct feature count returned for the fitted MapLibre rendered
  layer at capture time (`8,228` in the latest run), not a claim that every one of 9,273 payload
  rows is simultaneously query-rendered in a viewport. Exact payload rows and framebuffer paint
  are separate acceptance predicates.
- The pre-merge browser archives prove implementation behavior only. Certifiable v2 evidence must
  be regenerated by the production wrapper from clean `HEAD == origin/main` after merge.
- Literal item-1.3 Chrome DevTools/HAR evidence, a second human operator rehearsal, and original
  TOR sign-off remain external artifacts; this code does not substitute synthetic evidence.

### Recommended Tests / Validation

- Completed: full frontend `710 passed`; full API second run `628 passed`; latest focused map
  lifecycle `30 passed`; wrapper `10 passed`; evaluator `5 passed`; affected scope 3× `49 passed`.
- Completed: ESLint, TypeScript, production build/GIS chunk isolation, Ruff, per-project mypy,
  shell syntax, E2E TypeScript, and staged whitespace checks.
- Completed: latest enabled-browser run `1 passed (58.3s)` with budgets/counts/checks green and no
  runtime errors.
- Post-merge: run focused exact-SHA gates, production `demo-gis-acceptance`, then current-SHA warm
  external acceptance three times. Do not run the destructive cold gate without fresh
  `CONFIRM_VOLUME_RESET=1` authorization.

### Rollout Notes

- GIS activation remains fail-closed behind the approved source and bundle digests. The gate is
  warm and preserves Docker volumes.
- Browser evidence writes only to a non-clobbering external directory and retains finalized JSON,
  trace, video, support files, tool/source identity, and sibling SHA256SUMS.
- Backout is a normal PR revert; logical view and dark/unavailable GIS states remain intact.

### Formal disposition

- PASS. No findings block commit or the normal PR lifecycle.

## PR C implementation — GIS browser interaction/performance acceptance

### RED contracts and implementation

- Worktree/branch: `/Users/subhajlimanond/dev/worktrees/pwa-gis-browser-acceptance.20260810`,
  `feat/gis-browser-acceptance`, based on merged PR B SHA `d4da364a764755085691d23c7e6423e7f90611c1`.
- Map evidence RED: `GisNetworkView` exposed no browser-readable center/zoom/bearing/pitch or
  impact-zone state. The focused test failed on the missing attributes. GREEN adds camera evidence
  updated only from safe MapLibre reads and an explicit impact-zone flag without remounting the map.
- Archive RED: the dedicated evaluator import was absent. GREEN adds a deterministic v1 archive
  contract with raw long-task/input timing samples, exact cycle count, runtime errors, presentation
  machine metadata, exact 19/9,273 expected/source-loaded payload-row counts, nonzero full rendered evidence, and
  fail-closed 2,000/100/50 ms budgets.
- Harness RED: `scripts/demo-gis-acceptance.sh` did not exist. Eight behavioral tests now cover GIS
  activation/retention approvals, external-path enforcement including symlink resolution,
  noncanonical and dirty source refusal, strict test-mode identity, clean v2-test production,
  source drift invalidation, missing browser archive preservation, missing video invalidation,
  artifact hashes, and an external `SHA256SUMS` index.
- Browser journey: dedicated one-worker Chromium config always records trace/video and drives a
  normal baseline, focus-first useful render, wheel zoom, drag pan, reset, twenty proved zoom+pan
  cycles, min/max clamping, lazy full scope, independent scope cameras, 1280×720/1920×1080 resize,
  bound P-2 selection/details, pressure drop, highlighted real pipe, simulated dashed footprint,
  200-customer drawer, and normal recovery without Canvas or camera reset.
- The standard Topic 2 spec now reuses one shared Canvas PNG paint helper; the acceptance config is
  additive and does not change the dark-default score gate.

### Live-browser defects found and remediated

- A real enabled-bundle run exposed `querySourceFeatures=8228` for the 9,273-feature Rayong file.
  Root cause: `querySourceFeatures` is a loaded-tile query, not a total GeoJSON count. A duplicate-id
  RED also proved `pipe_id` cannot serve as a feature identity. Source evidence now publishes the
  exact active GeoJSON payload-row count only after MapLibre reports the source loaded, without
  overstating that value as an engine ingestion oracle; rendered evidence
  remains a separate distinct-`global_id` viewport/tile query. The live result is honestly
  `expected=9273`, `source-loaded payload rows=9273`, `rendered=8228`.
- Rapid full→focus→full switching restored a stale parent camera. A same-mount RED proved the child
  depended on an asynchronous parent prop flush. `GisNetworkView` now retains an internal camera
  per scope synchronously, reports it upward, and restores from the internal snapshot first.
- Fixed delays could misattribute wheel inertia to a following pan. A camera-revision RED added a
  browser-visible monotonic `moveend` counter; every one of the twenty wheel and pan operations now
  waits for its own settled revision. Zoom-limit saturation deliberately accepts no further
  `moveend` once clamped.

### Independent QCHECK round 1 and remediation

- HIGH launcher trust: production no longer executes ambient `pnpm`. It invokes the fixed
  `/opt/homebrew/bin/node` with the candidate's locked Playwright CLI, records both and the CLI
  SHA-256, and reserves PATH-based stubs for archives explicitly stamped `v2-test`.
- HIGH baseline: the browser spec applies `normal` before navigation and proves no highlight,
  footprint, or drawer before injecting the drop; `finally` repeats normal recovery.
- HIGH metric semantics: input timing now ends in a task scheduled from the next animation frame,
  after that frame's paint opportunity, rather than at the pre-paint rAF callback. The runbook names
  the conservative method and raw samples are archived.
- MEDIUM evidence durability: a missing browser archive becomes a structured invalid v2 record;
  the wrapper hashes every trace/video/support artifact, then writes a sibling `SHA256SUMS` over
  the finalized v2 JSON and every artifact. Harness coverage expanded from four to eight cases.

### Live enabled-GIS implementation evidence

- Approved local bundle: source fingerprint
  `57789296efa7351186a9a2bd917f0a553227321729a3c3dcec4fd0a47571e561`; exact bundle digest
  `566a6b1d7a5acde82b10ba19fa388ae2793d3e425879f3588c274a2d185610a7`.
- Preserved-volume Compose rebuild from the PR C worktree; no cold reset or volume removal.
- Dedicated real-browser pass: `1 passed (59.7s)`; v1 implementation archive at
  `/tmp/pwa-gis-prc-direct.KW34X9/archive.json`, with trace/video beside it.
- Metrics: warm first useful render `672 ms`; maximum interaction long task `61 ms`; p95
  input-to-post-paint `14.8 ms`. Counts: focus `19/19/19`; full `9273/9273/8228` rendered.
  All eleven interaction/camera/canvas/error/journey checks true; cycle count 20; runtime errors 0.
- Boundary: this is pre-merge implementation evidence at the PR B base SHA supplied to the archive.
  It does not certify the eventual merged PR C SHA; production wrapper acceptance is post-merge.

### Independent QCHECK round 2 and remediation

- HIGH evidence-tool trust: every production manifest fetch, JSON finalization, digest, checksum,
  and verdict operation now uses fixed `/usr/bin/python3`; the archive records its path and SHA-256.
  A PATH-forgery regression proves ambient `python3` cannot intercept evidence finalization.
- MEDIUM count semantics: DOM, archive, evaluator, tests, and runbook now say
  `source-loaded payload rows`, not source ingestion. Rendering remains an independent MapLibre
  query and framebuffer proof. A scope-generation guard prevents an old focus render from
  certifying a newly selected full source.
- LOW camera coverage: the browser compares both restored cameras, and a unit regression switches
  scope around a late `moveend`, proves attribution to the active scope/revision, and restores both.
- LOW artifact coverage: the harness now independently invalidates missing trace and missing video,
  and recomputes every external `SHA256SUMS` digest rather than checking filenames only.

### Final PR C gates before formal review

- Frontend full: `80 files / 710 tests passed`; ESLint, TypeScript, production build, and GIS
  dynamic-chunk isolation passed.
- API first full run: `625 passed / 1 failed`; the sole failure was stale coverage text claiming
  36 standard E2E specs after PR B added 2.1b. Updated to 37; the clean second full run passed
  `628 tests` in `302.92s`.
- Repo Ruff and per-project mypy (`api` 68, `simulator` 15, `ml` 13 source files) passed.
- Acceptance evaluator `5 passed`; wrapper harness `10 passed`; E2E TypeScript/discovery passed.
- Final affected frontend scope passed three consecutive runs (`49/49` each); latest GIS lifecycle
  suite passed `30 tests`; shell syntax and whitespace checks passed.
- Post-remediation real browser: `1 passed (58.3s)` with archive
  `/tmp/pwa-gis-prc-fresh-source.AmXTQz/archive.json`. Warm render `1,131 ms`, maximum long task
  `55 ms`, p95 input-to-post-paint `14.4 ms`; focus `19/19/19`, full
  `9273/9273/8228`; 20 cycles; all 11 checks true; no runtime errors.
- Boundary: these live runs are pre-merge implementation evidence. Formal g-check and exact
  post-merge production-wrapper acceptance remain required before PR C is complete.

## PR A post-merge exact-SHA verification (2026-08-10 17:36 +0700)

- PR: `#58`; squash merge SHA: `e7327dcf173381477c08a1c1f848d69707e7dc0b`.
- Clean detached worktree: `/Users/subhajlimanond/dev/worktrees/pwa-pr58-postmerge.20260810`.
- Verified `HEAD == origin/main == e7327dcf...`; worktree clean.
- API presentation scope: `2 passed`.
- Frontend affected scope: `64 passed`; `pnpm typecheck` passed; production build and GIS dynamic-chunk isolation passed.
- Primary checkout fast-forwarded to the exact merge SHA while preserving exactly its two pre-existing modified Coding Logs.

## PR B implementation — focus-first GIS scope and independent cameras

### RED (2026-08-10 17:40 +0700)

- Clean worktree/branch: `/Users/subhajlimanond/dev/worktrees/pwa-gis-scope-camera.20260810`, `feat/gis-scope-camera`, based on verified `e7327dcf...`.
- Added contracts for the missing scope selector, 19/9,273 manifest counts, scope-specific bounds, focus-first/lazy-full request order, in-place source changes, camera snapshot/restore, visible feature evidence, and the hydraulic-connectivity non-claim.
- Focused Vitest result: 4 files failed for the expected missing behaviors: `GisScopeSwitcher` absent, `scopeBounds` absent, full scope still fit to focus, camera `jumpTo`/snapshot absent, and no scope controls in the screen. Existing adjacent tests remained green.

### GREEN and wiring (2026-08-10 17:43 +0700)

- `GisScopeSwitcher` exposes manifest-derived `Map Ta Phut focus · 19 pipes` and `Rayong overview · 9,273 pipes`; focus remains the only initial network request and full is fetched once on demand then cached.
- A full-scope failure preserves the valid focus map and reports a scope-specific error; it does not downgrade the entire GIS feature or substitute geometry.
- `GisNetworkView` keeps one Map/WebGL instance while swapping the verified base GeoJSON source in place. It captures center/zoom/bearing/pitch per scope, restores a saved camera with `jumpTo`, and fits audited manifest bounds only on a scope's first visit. Logical/GIS unmounts preserve the active camera through screen-owned state.
- Readiness now requires the active scope's exact source-ingestion count and nonzero rendered linework. The UI exposes expected/source/rendered values without falsely requiring every full-network feature to be simultaneously query-rendered in the viewport.
- Live highlight/footprint updates remain isolated to `setFilter`/overlay `setData`; they do not enter the scope/camera effect.
- Visible provenance states REAL geometry/attributes, SIMULATED placement/telemetry/customer impact, and explicitly says shapefile proximity does not establish hydraulic connectivity.
- Focused Vitest: `54 passed`; TypeScript passed; ESLint passed; production build and GIS chunk-isolation passed. Playwright discovery parses the new real-bundle `2.1b` test: focus first, lazy/cached full, exact source count, nonzero rendered evidence, and preserved WebGL canvas identity.

### Independent QCHECK and remediation (2026-08-10 17:49 +0700)

The delegated read-only QCHECK reported one HIGH, two MEDIUM, and coverage/accessibility notes; all were accepted.

- HIGH: cleanup before MapLibre `load` saved the library's uninitialized/default camera and could poison the next focus entry. RED: leave GIS before firing `load`, re-enter, then `load` incorrectly used `jumpTo`. Fix: cleanup reports a camera only after the audited initial fit/restore has completed. GREEN: re-entry calls focus `fitBounds`, never default-camera `jumpTo`.
- MEDIUM: an unresolved lazy full request disabled both scope choices indefinitely. RED: gate the full response and click the still-valid focus choice; `aria-busy` stayed true. Fix: focus acts as cancel while full is pending; request generation is invalidated and an `AbortController` aborts transport, so a late completion cannot switch scope/camera.
- MEDIUM: `gisPipe` cleared before the optional full request succeeded, so a 503 erased valid focus-pipe details. RED: select bound pipe 4926, fail full, and details reverted to the prompt. Fix: clear the pipe only on a real cached/successful scope transition. GREEN: the focus map and 4926 details remain.
- Coverage: camera integration now restores both moved focus and moved full cameras, then proves the active focus camera survives a logical/GIS unmount. The explicit `Fit / Reset` control fits active audited bounds. The visible count overlay no longer uses a live-region role, avoiding repeated announcements on render events.

### Final PR B gates before formal review

- Full frontend Vitest: `80 files / 708 tests passed`.
- Focused final scope: `58 passed` across scope switcher, adapter, map lifecycle, and screen integration.
- ESLint, TypeScript, production build, and GIS dynamic-chunk isolation: passed.
- Playwright Topic 2 GIS discovery: `10 tests` parsed, including new real-bundle `2.1b`.
- Existing jsdom navigation and React `act(...)` warnings remain non-failing baseline noise; no new warning class was introduced by this slice.

## Review (2026-08-10 17:51 +0700) - working-tree

### Reviewed

- Repo: `/Users/subhajlimanond/dev/worktrees/pwa-gis-scope-camera.20260810`
- Branch: `feat/gis-scope-camera`
- Scope: staged working tree against `e7327dcf173381477c08a1c1f848d69707e7dc0b`
- Commands Run: staged name/stat/whitespace checks; bounded production/test/documentation patch inspection; exact scope/camera/request wiring searches; independent QCHECK; full and focused Vitest; ESLint; TypeScript; production build/chunk verification; Playwright discovery; three consecutive final affected-scope runs.

### Findings

CRITICAL

- None.

HIGH

- None. The independent pre-load camera-poisoning finding was remediated and regression-tested before this formal review.

MEDIUM

- None. The independent stalled-request cancellation and premature pipe-detail clearing findings were remediated and regression-tested before this formal review.

LOW

- None. The count overlay remains visible but is not a render-churn live region; selected scope buttons remain keyboard-focusable, and the pending full choice alone is disabled while focus provides cancellation.

### Open Questions / Assumptions

- The new real-bundle E2E is source-delivered and parses, but actual 9,273-feature browser execution remains deliberately deferred to the approved GIS-enabled exact-SHA environment. No dark-stack run can substitute for it.
- Full-network readiness uses exact source ingestion plus nonzero rendered/painted linework; it does not claim that all 9,273 features are simultaneously visible in a viewport. The visible overlay exposes actual rendered count for browser evidence.
- This PR adds the operator-facing fit/reset control and durable camera semantics. The 20-cycle, resize, incident-while-panned, trace/video, console/WebGL, and performance budgets remain the next dedicated acceptance slice.

### Recommended Tests / Validation

- Completed: full frontend `708 passed`; build/lint/typecheck and GIS chunk isolation green.
- Completed: final focused `58 passed` three consecutive times.
- Completed: Playwright discovery for all 10 Topic 2 GIS tests.
- Post-merge: run the focused unit/build gate at exact merge SHA. After the dedicated acceptance harness lands, rebuild an approved GIS-enabled exact SHA and execute the real browser interaction/performance contract.

### Rollout Notes

- No API, database, bundle schema, or activation-default change. GIS remains dark unless the independently approved source/bundle digests are supplied.
- Full Rayong network data loads only after explicit selection and remains in memory for the session. Cancelled or failed full loading preserves focus geometry, selection, and camera.
- Backout is a normal PR revert; the logical view and existing dark/unavailable GIS states remain intact.

### Formal disposition

- PASS. No findings block commit or the normal PR lifecycle.
