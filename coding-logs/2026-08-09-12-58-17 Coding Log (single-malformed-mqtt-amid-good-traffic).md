# Coding Log: single malformed MQTT message amid good traffic

- Created: 2026-08-09 12:58:17 +07
- Branch: `fix/single-malformed-mqtt`
- Base: `origin/main@f25f1ec2fcb5968da54fe1ccfd0e61722d960705`
- Protected primary checkout: preserved; its pre-existing modification to `coding-logs/2026-08-09 Coding Log (gate-debt-seed-import-mypy).md` is outside this worktree.
- Exploration note: Auggie semantic retrieval exceeded the mandatory two-second limit. Planning therefore uses direct inspection and exact-identifier searches across `CLAUDE.md`, `POC_SPEC.md`, `simulator/app/{config,models,publish}.py`, `simulator/tests/`, `api/app/{demo,ingest,service,db,models}.py`, `api/app/routes/`, `api/tests/`, `infra/docker-compose.yml`, `infra/env.sample`, `scripts/demo-scenario.sh`, `e2e/lib/api.ts`, `e2e/tests/topic1-pipeline.spec.ts`, `web/src/features/{pipeline,twin}/`, and `docs/demo-runbook.md`.

## Settled requirement

Item 1.5 must demonstrate the literal rubric contract: one invalid Asset-ID MQTT envelope is automatically dead-lettered while the ordinary valid publisher remains live. Evidence must show accepted telemetry before the injection, exactly one corresponding DLQ row, and accepted telemetry after it without switching the simulator back to normal. The change must retire ambiguous all-bad or direct-database fault paths rather than add another one.

## Plan Draft A — one special tick in the existing simulator

### Overview

Keep `FAULT_MODE=bad_asset`, but make only a fixed tick invalid and make every other tick normal. Remove the raw `malformed` mode, then strengthen browser evidence around the one bad tick.

### Files to Change

- `simulator/app/models.py`, `simulator/app/publish.py`: make bad-asset mode a one-tick sequence and remove raw-malformed runtime mode.
- `simulator/tests/test_publish.py`, `simulator/tests/test_impl_publish.py`: pin good/bad/good ordering and retire obsolete malformed-mode tests.
- `scripts/demo-scenario.sh`, `infra/docker-compose.yml`, `infra/env.sample`, `e2e/lib/api.ts`: narrow the operator/config vocabulary.
- `e2e/tests/topic1-pipeline.spec.ts`: assert exact DLQ delta and accepted rows before/after.
- `web/src/features/pipeline/DlqTable.tsx`, `web/src/features/pipeline/pipelineComponents.test.tsx`: show the producer run id for correlation.
- `docs/demo-runbook.md`, `e2e/README.md`, evidence-document tests: describe and pin the new proof.

### Implementation Steps

1. Add RED tests for `bad_asset` ticks `0,1,2` producing valid, invalid, valid envelopes and for one DLQ delta with accepted-row growth on both sides.
2. Confirm the focused simulator and E2E contracts fail because every current `bad_asset` envelope is invalid and the current E2E resets the simulator before proving recovery.
3. Add `effective_mode_for_tick()` and remove `FaultMode.MALFORMED` plus its raw-payload branch.
4. Add run-id rendering to `DlqTable` and strengthen the live browser assertion.
5. Format and run focused simulator, web, API, and E2E gates.

Functions:

- `effective_mode_for_tick(configured_mode, tick)`: select the single invalid tick; return `normal` for all later ticks.
- `DlqRow`: render `run_id` beside asset, reason, and raw payload.

### Test Coverage

- `test_bad_asset_mode_emits_one_invalid_envelope_only`: exact one rejection candidate in sequence.
- `test_bad_asset_mode_returns_to_normal_without_reset`: later messages are valid automatically.
- `1.5 — one bad Asset ID...`: same DOM sees good, one DLQ, good.
- `DlqTable renders run id`: browser-visible producer correlation.

### Decision Completeness

- Goal: replace all-bad behavior with one invalid Asset ID amid valid messages.
- Non-goals: no schema/migration, no cold-volume reset, no item-1.3 HAR capture, no latency or reconnect redesign.
- Success criteria: exact DLQ delta `+1`; telemetry grows before and after; unknown ID and run id visible; no raw-malformed mode remains.
- Public interfaces: `FAULT_MODE=malformed` is removed; `bad_asset` remains a simulator mode; no endpoint/schema change.
- Failure modes: broker/publish failure fails closed through the existing publisher result; QoS 1 remains; DB rejection remains atomic; normal traffic resumes by sequence policy.
- Rollout/backout: one source-only compose rebuild; revert the commit to restore old behavior; watch conservation, DLQ delta, and accepted-row KPI.
- Acceptance: focused tests, all package gates, three reliability runs, live topic-1 browser test.

### Dependencies

Running Mosquitto/TimescaleDB/API/web stack for live proof; no new package dependency.

### Validation

Run simulator tests, API ingest tests, web component tests, TypeScript, full package gates, compose preflight, and the focused item-1.5 Playwright spec.

### Wiring Verification

| Component | Entry Point | Registration Location | Schema/Table |
|---|---|---|---|
| `effective_mode_for_tick` | `publish.run()` via `_next_message()` | direct call in `simulator/app/publish.py` | telemetry envelope v1 |
| run-id DLQ cell | `/pipeline` -> `PipelineMonitorScreen` | existing `DlqTable` import | `dead_letter.run_id` |
| strengthened E2E | `make demo-e2e` | Playwright discovery | `ingress_ledger`, `telemetry`, `dead_letter` |

### Cross-Language Schema Verification

No migration. Python reads/writes `ingress_ledger`, `telemetry`, and `dead_letter`; SQL migration `002_ingest_identity.sql` adds `run_id` to all three; TypeScript `DlqItem.run_id` already mirrors the API.

### Decision-Complete Checklist

- No open implementer decision; all interface removals are named.
- Every behavior has a defect-sensitive test and concrete gate.
- Wiring covers runtime, UI, and evidence.
- Backout and monitoring are explicit.

## Plan Draft B — one-shot publisher beside uninterrupted normal traffic

### Overview

Keep the normal simulator service running and invoke a separate one-shot QoS-1 publisher for item 1.5. Remove continuous `bad_asset`/`malformed` simulator modes and delete the demo director's direct-database DLQ shortcut, leaving one literal MQTT validation path.

### Files to Change

- `simulator/app/models.py`, `simulator/app/publish.py`, new `simulator/app/inject_bad_asset.py`: narrow continuous modes and add one-shot invalid-Asset-ID publication with structured correlation output.
- `simulator/tests/test_publish.py`, `simulator/tests/test_impl_publish.py`: real-broker good -> one bad -> good proof and unit contracts.
- `scripts/demo-scenario.sh`, `infra/docker-compose.yml`, `infra/env.sample`, `Makefile`: make `MODE=bad_asset` run the one-shot container without recreating the simulator; remove `malformed` vocabulary.
- `api/app/demo.py`, `api/app/models.py`, `api/app/routes/demo.py`, `api/tests/test_demo_scenario.py`: remove the direct-DLQ `bad_asset` director behavior.
- `web/src/features/twin/DemoScenarioPanel.tsx`, its tests, `e2e/lib/api.ts`, `e2e/tests/scenario-transitions.spec.ts`: remove the ambiguous direct-DLQ UI/API action.
- `web/src/features/pipeline/DlqTable.tsx`, `pipelineComponents.test.tsx`: display producer run id.
- `api/tests/test_pipeline_e2e.py`: pin exact one invalid Asset ID between valid messages with conservation.
- `e2e/tests/topic1-pipeline.spec.ts`: same-DOM accepted-before/exact-one-DLQ/accepted-after proof with no reset in the proof interval.
- `docs/demo-runbook.md`, `e2e/README.md`, `api/tests/test_evidence_docs.py`: document and statically pin the sole real-MQTT path.

### Implementation Steps

1. Add RED unit/integration tests for `make_bad_asset_envelope()`, `publish_bad_asset_once()`, the operator script contract, exact API conservation, run-id rendering, and the same-DOM browser sequence.
2. Run focused tests and record failures: no one-shot module exists; `bad_asset` currently recreates an all-bad simulator; the director still writes a DLQ pair directly.
3. Implement `make_bad_asset_envelope()` and `publish_bad_asset_once()` using the existing connection/PUBACK discipline, plus a small module entry point that prints run/message/topic/asset correlation.
4. Branch `demo-scenario.sh`: continuous signal modes recreate the simulator; `bad_asset` runs the one-shot container alongside the untouched simulator and prints the correlation record.
5. Delete the raw-malformed continuous mode and the direct database DLQ scenario across backend/UI/E2E types and tests.
6. Render `run_id` in the DLQ table and strengthen item-1.5 E2E to require good committed rows before, exactly one DLQ increment, the matching row, and later committed rows while DLQ remains exactly `+1`.
7. Refactor minimally, format, run focused gates, then full gates and three reliability runs.

Functions:

- `make_bad_asset_envelope(dev, tick, run_id)`: build one schema-valid envelope whose only invalid domain field is `asset_id` and whose run/message identity is retained.
- `publish_bad_asset_once(cfg)`: connect, publish exactly one QoS-1 bad envelope, await PUBACK, disconnect, and return its correlation record; fail closed on broker failure.
- `inject_bad_asset.main()`: CLI entry that emits machine-readable correlation data and a nonzero exit on failure.
- `demo-scenario.sh` bad-asset branch: run the one-shot publisher without recreating the normal simulator.
- `DlqRow`: render the producer `run_id` for operator correlation.

### Test Coverage

- `test_make_bad_asset_envelope_only_changes_asset_identity`: preserve typed envelope and producer identity.
- `test_bad_asset_once_is_surrounded_by_normal_broker_traffic`: real broker receives good, one bad, good.
- `test_bad_asset_once_fails_when_broker_unavailable`: operator command fails closed.
- `test_one_bad_asset_between_good_messages_conserves`: two telemetry rows plus one DLQ row.
- `test_demo_director_rejects_removed_bad_asset_mode`: no direct-database fallback remains.
- `DlqTable renders producer run id`: visible correlation in error table.
- `1.5 — exactly one bad Asset ID...`: same DOM proves uninterrupted accepted flow.
- `test_item15_docs_require_one_shot_mqtt_path`: narration cannot regress to all-bad/direct insert.

### Decision Completeness

- Goal: one and only one invalid-Asset-ID MQTT delivery while the normal publisher continues uninterrupted.
- Non-goals: no raw corrupt-JSON demonstration, no database migration, no production control-plane endpoint, no cold reset, no item-1.3 capture.
- Success criteria: normal service identity remains running; one PUBACKed bad envelope; one matching DLQ row/run id; accepted telemetry before and after; conservation holds; no second item-1.5 injection path.
- Public interfaces: `make demo-scenario MODE=bad_asset` remains the operator contract but changes from service recreation to one-shot sidecar execution; `FAULT_MODE` accepts only `normal|anomaly|pressure_drop`; `POST /api/demo/scenario` no longer accepts `bad_asset`; no endpoint added and no schema migration.
- Failure modes: broker unreachable or PUBACK timeout exits nonzero (fail closed); duplicate/redelivery remains ledger-idempotent by message id; DB outage remains unacked/retried by existing consumer; one-shot failure does not stop normal traffic; shell generates/prints a non-secret run id.
- Rollout/backout: rebuild simulator/API/web; existing volumes are preserved; revert commit if needed. Monitor one-shot exit, DLQ delta, conservation `holds`, and telemetry KPI growth.
- Acceptance: focused RED/GREEN commands, all package gates, three full relevant test runs, compose preflight, live item-1.5 browser proof, QCHECK, formal g-check, PR/merge/post-merge verification.

### Dependencies

Existing Paho/Mosquitto, Compose, TimescaleDB, and browser stack only. No new third-party dependency.

### Validation

Verify source contracts, real-broker ordering, API disposition/conservation, web rendering, TypeScript wiring, script behavior, live compose service continuity, and same-DOM browser evidence.

### Wiring Verification

| Component | Entry Point | Registration Location | Schema/Table |
|---|---|---|---|
| `inject_bad_asset.py` | `make demo-scenario MODE=bad_asset` | `scripts/demo-scenario.sh` -> Compose `run simulator` | telemetry-envelope v1; `ingress_ledger`/`dead_letter` |
| `publish_bad_asset_once` | module `main()` | import in `inject_bad_asset.py` | envelope `message_id`, `run_id`, `asset_id` |
| bad-asset removal | `POST /api/demo/scenario` validation | `DemoScenarioRequest.mode` | removes `DEMO_DLQ` write path |
| run-id DLQ cell | `/pipeline` | `PipelineMonitorScreen` -> `DlqTable` | `dead_letter.run_id` via `/api/dlq` |
| item-1.5 E2E | `make demo-e2e` | Playwright discovery and `setFault()` | global conservation plus visible DLQ row |

### Cross-Language Schema Verification

No migration. `infra/db/002_ingest_identity.sql` defines `run_id` on ledger, telemetry, and dead letter; `api/app/db.py` writes/reads those columns; `web/src/features/pipeline/types.ts` already defines nullable `DlqItem.run_id`. The one-shot envelope uses the existing JSON schema and the consumer's existing `validate()` unknown-asset rejection.

### Decision-Complete Checklist

- No open implementer decisions.
- Public operator/config/API changes are explicit.
- Every behavior and removed ambiguity has a failing test target.
- Exact validation commands and runtime evidence are defined.
- Wiring covers CLI -> container -> MQTT -> consumer -> DB -> API -> browser.
- Rollout is non-destructive and backout is a single revert.

## Comparative Analysis

Draft A is smaller and reuses the existing service mode, but its Compose recreation creates a publisher discontinuity exactly where the requested proof needs uninterrupted normal traffic. It also leaves `bad_asset` as a continuous-service configuration that can regress to all-bad behavior.

Draft B has more deletions because it removes the direct-DLQ demo shortcut, but it gives the strongest causal chain: the existing normal publisher never stops; a separate command publishes one identified invalid envelope; the ordinary consumer writes the one DLQ row; the same browser shows accepted-row growth around it. It also preserves the rubric's exact invalid Asset-ID case instead of switching the scored proof to raw corrupt JSON, whose payload cannot carry producer identity.

Both follow repository TDD, typed interfaces, QoS-1, conservation, and visible-SIMULATED requirements. Draft B better satisfies the user's exact-one, continuous-good, correlated-evidence, and no-ambiguous-path requirements.

## Unified Execution Plan

Adopt Draft B.

### Overview

Deliver one unambiguous item-1.5 flow: the normal simulator keeps publishing, while `make demo-scenario MODE=bad_asset` launches a one-shot QoS-1 invalid-Asset-ID publisher. The existing consumer automatically dead-letters that envelope; the pipeline page displays its run id and proves accepted telemetry on both sides with an exact DLQ delta of one.

### Files to Change

- Simulator: `simulator/app/models.py`, `simulator/app/publish.py`, `simulator/app/inject_bad_asset.py`, `simulator/tests/test_publish.py`, `simulator/tests/test_impl_publish.py`.
- Operator wiring: `scripts/demo-scenario.sh`, `Makefile`, `infra/docker-compose.yml`, `infra/env.sample`.
- Remove direct shortcut: `api/app/demo.py`, `api/app/models.py`, `api/app/routes/demo.py`, `api/tests/test_demo_scenario.py`, `web/src/features/twin/DemoScenarioPanel.tsx`, `web/src/features/twin/DemoScenarioPanel.test.tsx`, `e2e/lib/api.ts`, `e2e/tests/scenario-transitions.spec.ts`.
- Evidence: `api/tests/test_pipeline_e2e.py`, `web/src/features/pipeline/DlqTable.tsx`, `web/src/features/pipeline/pipelineComponents.test.tsx`, `e2e/tests/topic1-pipeline.spec.ts`, `docs/demo-runbook.md`, `e2e/README.md`, `api/tests/test_evidence_docs.py`.
- Lifecycle: this Coding Log and `.codex/coding-log.current`.

### TDD Implementation Steps

1. Add/stub all tests named below before product edits.
2. Run focused simulator/API/web/static tests and confirm RED for the right reasons: missing one-shot function/module, current all-bad service recreation, direct-DLQ shortcut still accepted, absent run-id cell, and weak E2E sequence.
3. Implement the smallest simulator and script wiring to publish one identified bad envelope beside normal traffic.
4. Remove raw-malformed/all-bad and direct-DLQ public paths; update types and callers together.
5. Add the run-id cell and exact browser evidence; refactor only duplicated wording/helpers.
6. Run formatter, lint, typecheck, focused tests, builds, real-broker/API integration, full suites, and three consecutive reliability runs.
7. Verify runtime wiring and service continuity, then independent QCHECK and formal staged-working-tree g-check.
8. Commit, push, create the standard GitHub PR, inspect hosted checks, use the explicitly authorized admin merge if checks remain unavailable, synchronize local main without touching its protected dirty log, and run exact merged-SHA post-merge verification.

Functions:

- `make_bad_asset_envelope(dev, tick, run_id)`: return a standard telemetry envelope with the known deliberate unknown asset id while retaining producer correlation.
- `publish_bad_asset_once(cfg)`: perform exactly one bounded QoS-1 publish and return the envelope/topic record.
- `inject_bad_asset.main()`: operator-safe one-shot module entry with JSON output and nonzero failure.
- `DlqRow`: add visible run id and stable `data-run-id` evidence.

### Test Coverage

- Simulator `test_make_bad_asset_envelope_only_changes_asset_identity` — preserves all fields except invalid asset identity.
- Simulator `test_bad_asset_once_is_surrounded_by_normal_broker_traffic` — real broker observes good, one bad, good.
- Simulator `test_bad_asset_once_fails_when_broker_unavailable` — one-shot command fails closed.
- API `test_one_bad_asset_between_good_messages_conserves` — exactly two accepted and one rejected.
- API/demo `test_bad_asset_is_not_a_direct_demo_mode` — shortcut cannot bypass MQTT.
- Web `DlqTable renders producer run id` — error table exposes correlation.
- E2E `1.5 — exactly one bad Asset ID...` — same DOM observes good/+1 DLQ/good.
- Static docs `test_item15_narration_requires_one_shot_mqtt` — forbids all-bad and direct-insert claims.

### Decision Completeness

- Goal, non-goals, public interface changes, exact success criteria, edge behavior, fail-closed choices, rollout, observability, and backout are locked as in Draft B.
- `bad_asset` stays only as the operator `MODE` token handled by the script; it is not a continuous simulator setting or demo-director API mode.
- The deliberately invalid message is JSON/schema-shaped with an unknown Asset ID because that is the literal 1.5 rubric and carries producer identity; raw non-JSON remains covered in consumer validation tests but is not a scored operator path.
- No destructive cold acceptance will run without fresh authorization; this lifecycle uses existing volumes and clean external evidence paths.

### Dependencies

Existing simulator image, Paho, Mosquitto, API consumer, TimescaleDB, and web stack. The running primary Compose stack may be used only after services affected by this branch are rebuilt/recreated from the clean worktree.

### Validation

- Focused: simulator unit/integration; API ingest/demo/static-doc tests; web pipeline/twin tests; E2E TypeScript and topic-1 test.
- Full: simulator/API/web/ML tests, Ruff, mypy, web lint/typecheck/build, E2E TypeScript, GIS chunk verification, compose preflight.
- Reliability: three consecutive relevant full-suite runs as required by `g-coding`.
- Runtime: capture simulator service container id before and after one-shot; require unchanged id and running state, exact DLQ `+1`, visible matching run id, conservation true, and accepted telemetry growth after injection.

### Wiring Verification

| Component | Entry Point | Registration Location | Schema/Table |
|---|---|---|---|
| `inject_bad_asset.main` | `make demo-scenario MODE=bad_asset` | `scripts/demo-scenario.sh` uses Compose one-off `simulator` image | telemetry envelope v1 |
| `publish_bad_asset_once` | `inject_bad_asset.main` | explicit import; real call outside tests | MQTT `pwa/telemetry/{BAD_ASSET_ID}` |
| existing validation/disposition | API subscriber `service._classify` | API lifespan MQTT service | `ingress_ledger`, `dead_letter` |
| run-id display | browser `/pipeline` | `PipelineMonitorScreen` imports `DlqTable` | `/api/dlq` -> `dead_letter.run_id` |
| exact item-1.5 proof | `make demo-e2e` | Playwright topic-1 discovery, `setFault('bad_asset')` invokes script/operator contract | all-run counters plus visible newest row |
| removed direct shortcut | demo route request validation | `DemoScenarioRequest` excludes `bad_asset`; panel excludes button | no `source='DEMO_DLQ'` writes remain |

### Cross-Language Schema Verification

Verified existing names: Python `api/app/db.py` uses `ingress_ledger`, `telemetry`, `dead_letter`; SQL `infra/db/002_ingest_identity.sql` adds `run_id` to each; TypeScript already consumes `DlqItem.run_id`. No migration or column change is planned.

### Acceptance Checks

- Focused RED then GREEN commands will be recorded verbatim in the implementation summary.
- `pytest`, `ruff check .`, and `mypy .` in affected Python packages.
- `pnpm test`, `pnpm typecheck`, `pnpm lint`, `pnpm build` in `web`; E2E TypeScript and focused Playwright.
- `make demo-preflight`, non-destructive live item-1.5 proof, and exact-SHA provenance checks.
- Independent QCHECK plus primary-thread formal `g-check` on the staged working tree.

### Decision-Complete Checklist

- [x] No open decisions remain.
- [x] Every changed public token/API mode is listed.
- [x] Every behavior change has a defect-sensitive test.
- [x] Validation is specific and scoped.
- [x] Wiring covers every new entry point and removed shortcut.
- [x] Rollout is non-destructive; backout is revert/rebuild.

## TDD RED (2026-08-09 13:15 +07)

- Tests added/changed before product code:
  - `test_make_envelope_bad_asset_uses_original_id_for_message_id`
  - `test_bad_asset_once_is_surrounded_by_normal_broker_traffic`
  - `test_bad_asset_once_fails_closed_when_broker_is_unavailable`
  - `test_one_bad_asset_is_dispositioned_between_good_messages`
  - `test_bad_asset_is_not_a_direct_database_demo_mode`
  - `test_item15_uses_one_shot_mqtt_without_a_direct_database_shortcut`
  - DLQ run-id rendering assertion and removal of the direct-DLQ panel control
  - strengthened item-1.5 Playwright sequence
- RED command: `/Users/subhajlimanond/dev/pwa-bigdata-demo/api/.venv/bin/pytest tests/test_impl_publish.py tests/test_publish.py -q` from `simulator/`.
  - Result: collection failed because `make_bad_asset_envelope` and `publish_bad_asset_once` were absent from `app.publish`.
- RED command: `/Users/subhajlimanond/dev/pwa-bigdata-demo/api/.venv/bin/pytest tests/test_evidence_docs.py -q` from `api/`.
  - Result: 1 failed, 11 passed; the panel still contained `bad_asset`, and the required one-shot script wiring was absent.
- RED command: `pnpm test -- src/features/pipeline/pipelineComponents.test.tsx src/features/twin/DemoScenarioPanel.test.tsx` from `web/`.
  - Result: 2 failed, 20 passed; no run-id cell/data attribute existed and the direct-DLQ button was still rendered.
- Environment note: the first simulator attempt with host `python3` failed before collection because host Python lacks Paho. The repeated command above used the repository API venv (which carries the shared MQTT/test dependencies) and produced the intended missing-symbol RED.

## Implementation Summary (2026-08-09)

- Replaced the continuous `FaultMode.BAD_ASSET`/`MALFORMED` paths with a separate
  `python -m app.inject_bad_asset` one-shot QoS-1 publisher. The long-running simulator now
  accepts only `normal`, `anomaly`, and `pressure_drop`.
- `make demo-scenario MODE=bad_asset` now:
  - resolves the existing simulator container;
  - fails closed unless it is running with `FAULT_MODE=normal`;
  - launches one short-lived, no-dependency Compose container from the simulator image;
  - waits for PUBACK and prints JSON containing the run, message, asset, topic, and QoS;
  - never recreates or resets the normal simulator.
- Each command receives a unique UUID5 message identity even when a caller deliberately
  reuses `RUN_ID`; the published envelope itself retains that identity for QoS-1
  redelivery idempotency.
- Removed the independent direct-database `bad_asset` demo API/UI path and its
  `DEMO_DLQ` provenance vocabulary. The sole operator path now traverses Mosquitto,
  validation, disposition, TimescaleDB, the DLQ API, and the browser.
- Added a visible Run ID column and `data-run-id` to the DLQ table. The same-DOM browser
  proof requires accepted telemetry before injection, DLQ exactly `+1`, a row matching
  both the unknown Asset ID and run ID, and at least three later accepted rows while the
  DLQ remains exactly `+1`.
- Added behavioral shell tests for missing/stopped/non-normal simulator refusal and the
  normal one-shot path, a real-broker good/bad/good and QoS-1 assertion, exact
  ingest/conservation coverage, duplicate-run identity coverage, removal tests, and
  evidence-document drift guards.

## Runtime Evidence (candidate working tree)

- Compose preflight: `DEMO READY`; volumes were preserved.
- Stable one-shot run: `item15-stable-20260809-1355`.
  - simulator container before/after:
    `b8ba6d9584256c4739f0a6cca6ce100b1cbf5bf904089468c2295d73864aa74c`
    (unchanged);
  - committed telemetry: `141902 -> 141912 -> 141941`;
  - DLQ: `370 -> 371` (exactly `+1`);
  - stored message: `cb86c71e-9c93-5116-b596-f354f2da38ce`, run
    `item15-stable-20260809-1355`, asset `PWA-UNKNOWN-DEVICE-000`;
  - focused Playwright item 1.5: `1 passed` in 11.3 s.
- Negative live proof: beside an anomaly-mode simulator the command exited `1` with
  `REFUSED: item 1.5 requires FAULT_MODE=normal`; the simulator was then restored to
  normal. No volume reset was performed.

## Independent QCHECK and Remediation

- Stabilized-tree QCHECK reported no CRITICAL or HIGH findings.
- Remediated every reported MEDIUM/LOW item before formal review:
  - behavioral shell tests now cover missing, stopped, anomaly, and normal paths;
  - the real-broker test pins QoS 1 for the bad delivery;
  - the envelope schema documents both UUID5 identity forms;
  - the older DREP operator-contract row now describes the one-shot exception.
- The earlier QCHECK report that found missing symbols observed a transient cleanup state;
  it was explicitly discarded and rerun after the working tree was stabilized.

## Quality Gates

- Reliability record before the final test-only QCHECK additions:
  - API: three consecutive full runs, `558 passed` each;
  - simulator: three consecutive full runs, `47 passed` each;
  - web: three consecutive full runs, `77 files / 687 tests` each;
  - ML: three consecutive full runs, `50 passed` each.
- Final/current source gates:
  - simulator: `48 passed`; Ruff clean; mypy clean (15 source files);
  - web: `77 files / 687 tests`; typecheck and lint clean; production build and GIS
    chunk isolation clean;
  - ML: `50 passed`; Ruff clean; mypy clean (13 source files);
  - E2E TypeScript clean; Playwright discovery `36 tests`; focused item 1.5 passed;
  - API: `562 passed` in 265.57 s; Ruff clean; mypy clean (63 source files).

## Review (2026-08-09 14:06:07 +0700) - staged working tree

### Reviewed
- Repo: `/Users/subhajlimanond/dev/worktrees/pwa-single-malformed-mqtt.20260809`
- Branch: `fix/single-malformed-mqtt`
- Scope: staged working tree against `f25f1ec2fcb5968da54fe1ccfd0e61722d960705`
- Commands Run: staged status/name/stat and targeted staged diffs; exact-string removal
  searches; `git diff --staged --check`; `bash -n scripts/demo-scenario.sh`; simulator,
  API, web, ML, E2E TypeScript, compose preflight, live one-shot/refusal proofs, and
  focused Playwright as recorded above. Auggie had already exceeded its required
  two-second limit, so review used the mandated direct-inspection fallback.

### Findings
CRITICAL
- None.

HIGH
- None.

MEDIUM
- None.

LOW
- None.

No findings. The staged patch has one operator path, fails closed without a running
normal publisher, publishes one correlated QoS-1 envelope, removes the all-bad and
direct-database alternatives, and proves accepted traffic on both sides plus exact DLQ
disposition through unit, integration, behavioral shell, and same-DOM browser coverage.

### Open Questions / Assumptions
- Hosted GitHub checks are not assumed available; their actual rollup must be inspected
  after PR creation. The user has explicitly authorized admin merge when the local
  exact-candidate gates are the available lifecycle gate.
- This change does not close item 1.3 or final Gate A2 acceptance. Current runtime proof
  is warm and preserved existing volumes; destructive cold acceptance remains outside
  this authorization.

### Recommended Tests / Validation
- Create the commit and PR from exactly this staged tree.
- Inspect hosted check availability without watch mode.
- After merge, rebuild/recreate affected services from clean merged `origin/main` and
  repeat preflight plus the exact one-shot continuity/DLQ proof.

### Rollout Notes
- No schema migration or volume reset is required.
- `FAULT_MODE` no longer accepts `bad_asset` or `malformed`; item 1.5 remains available
  only as `make demo-scenario MODE=bad_asset`.
- `POST /api/demo/scenario` no longer accepts `bad_asset`; callers must use the MQTT
  operator command. Backout is a source revert and service rebuild.

## Review (2026-08-09 14:07:14 +0700) - final remediation verification

### Reviewed
- Repo: `/Users/subhajlimanond/dev/worktrees/pwa-single-malformed-mqtt.20260809`
- Branch: `fix/single-malformed-mqtt`
- Scope: final staged-working-tree remediation
- Commands Run: independent QCHECK closure; targeted script/doc diff; `bash -n
  scripts/demo-scenario.sh`; `pytest api/tests/test_demo_scenario_script.py
  api/tests/test_evidence_docs.py -q` (`16 passed`); `git diff --check`.

### Findings
CRITICAL
- None.

HIGH
- None.

MEDIUM
- None.

LOW
- None.

No findings. Independent closure confirmed its four original findings closed, then found
one stale operator-comment LOW. The prologue now explicitly distinguishes continuous
mode recreation from the one-shot `bad_asset` publisher, and the targeted gates pass.

### Open Questions / Assumptions
- None beyond the hosted-check and non-destructive acceptance boundaries recorded above.

### Recommended Tests / Validation
- Proceed with commit/PR and clean merged-SHA post-merge runtime verification.

### Rollout Notes
- Documentation-only final remediation; runtime contract and rollback remain unchanged.

## Implementation (2026-08-10 07:57:35 +0700) - Gate A2 exact-SHA evidence lifecycle

### Scope and lifecycle boundary

- Branch: `fix/gate-a2-exact-sha-evidence`, isolated from protected local `main`, based on
  `fe31fec8e52b36ca49211ee8ae145c27aad9a70b`.
- Corrected the closure order to merge first, then rebuild and capture literal Chrome DevTools
  evidence from a clean detached worktree at the merged SHA. No runtime acceptance, rehearsal,
  DevTools capture, or destructive cold reset was run before merge.
- Auggie exceeded the required two-second response limit; implementation and review discovery
  used direct inspection and exact-string search.

### Tests first and implementation

- Added shell-level behavioral tests for canonical remote selection, a freshly fetched
  `origin/main`, clean source before/after, external absolute evidence paths, inherited Git
  repository-selection poisoning, remote advance during the run, and item-1.3 binding.
- Hardened `scripts/demo-rehearsal.sh` to refuse before preflight unless source and evidence
  provenance are certifiable; its v2 archive now records trusted source snapshots and the
  revalidated item-1.3 manifest filename/runtime/hash.
- Added a Chrome HAR sanitizer/verifier and CLI with exact endpoint/method/status/payload,
  `Server-Timing`, arithmetic-mean, secret removal, PNG, SHA-256, clean source, canonical remote,
  and exact freshly fetched `origin/main` contracts.
- Adversarial verifier tests first exposed six revalidation holes in manifest claims/minimal HAR
  handling. The final suite also covers a coherently rewritten/rehashed 600 ms HAR, symlink
  artifact escape, stale/noncanonical/dirty candidates, and poisoned Git environment variables.
- Added per-run pipeline-test cleanup so the existing real endpoint corroboration is independent
  of test order; the previously failing pipeline-then-predict order is green.

### Independent QCHECK disposition

- HIGH: revalidation did not independently enforce the 500 ms mean. Fixed and regression-tested
  with a fully rewritten and rehashed over-budget bundle.
- HIGH: the item-1.3 CLI did not enforce clean canonical exact-main source. Fixed with trusted Git,
  a fresh fetch, source snapshots, and dirty/noncanonical/stale/poisoned-environment tests.
- HIGH: rehearsal did not require or record item-1.3 evidence. Fixed by preflight revalidation and
  hash-binding the manifest into the v2 archive.
- MEDIUM: artifact symlinks could escape the evidence directory. Fixed with strict resolved
  regular-file validation and a symlink regression.
- MEDIUM: `remote_verified_after` could remain true after remote-ref drift. Fixed and covered by a
  remote-advance-during-rehearsal regression.
- LOW/residual: screenshots require explicit human visual review; the utility validates PNG
  structure, dimensions, attestation, and hashes but honestly does not claim OCR/semantic proof.

### Quality gates

- Focused item-1.3 plus rehearsal contracts: three consecutive runs, `42 passed` each
  (`7.33 s`, `7.77 s`, `7.52 s`).
- Full API suite including real integration fixtures: `604 passed in 276.14 s`.
- Ruff clean for all API app/tests and the new verifier; strict API mypy clean (25 app source
  files); verifier mypy clean; `bash -n scripts/demo-rehearsal.sh` clean.
- Make help exposes `demo-acceptance-3x`, `demo-verify-item13-evidence`, and the item-1.3-bound
  `demo-rehearsal` target.

## Review (2026-08-10 07:59:13 +0700) - staged working tree

### Reviewed
- Repo: `/Users/subhajlimanond/dev/worktrees/pwa-gate-a2-exact-sha-evidence.20260810`
- Branch: `fix/gate-a2-exact-sha-evidence`
- Scope: staged working tree against `fe31fec8e52b36ca49211ee8ae145c27aad9a70b`
- Commands Run: staged status/name/stat/check; targeted staged diffs and direct reads; exact-string
  wiring searches; three focused pytest runs (`42 passed` each); full API pytest (`604 passed`);
  Ruff; strict mypy; Bash syntax; Make help. Auggie exceeded its two-second limit earlier, so the
  required direct-inspection fallback was used.

### Findings
CRITICAL
- None.

HIGH
- None.

MEDIUM
- `scripts/lib/item13_har_evidence.py:586-594` writes a manifest whose JSON says `result: passed`
  before the final current-source comparison. If source changes between the captured snapshots and
  that final check, the command correctly raises but leaves passed-looking sanitized output behind.
  Rehearsal would reject it on revalidation, yet the failed capture directory is unnecessarily
  ambiguous to an operator. Remove only the two newly created outputs when final verification
  fails, and add a source-drift regression proving no manifest/HAR survives.

LOW
- None.

### Open Questions / Assumptions
- Literal screenshot semantics remain a human Chrome DevTools review boundary by design; PNG
  structure, dimensions, redaction attestation, and hashes are machine-checked.
- Hosted checks and the literal Chrome surface are not assumed available until inspected at their
  correct post-PR/post-merge lifecycle stages.

### Recommended Tests / Validation
- Add and run the source-drift cleanup regression, then repeat focused pytest, Ruff, mypy, Bash
  syntax, staged diff check, and formal finding closure before commit.
- After PR merge, rebuild only from a clean detached worktree at the merge SHA. Do not capture or
  run warm acceptance/rehearsal before that point.

### Rollout Notes
- The rehearsal now requires `ITEM13_EVIDENCE_MANIFEST` in the same absolute external directory as
  its archive. This is an intentional fail-closed contract change.
- No database migration or volume reset is involved. Cold reset remains separately authorized and
  must not be run in this lifecycle.

## Review (2026-08-10 08:00:12 +0700) - final remediation verification

### Reviewed
- Repo: `/Users/subhajlimanond/dev/worktrees/pwa-gate-a2-exact-sha-evidence.20260810`
- Branch: `fix/gate-a2-exact-sha-evidence`
- Scope: formal-review remediation in the working tree
- Commands Run: targeted source/test inspection; focused pytest (`43 passed in 8.67 s`); Ruff;
  verifier mypy; Bash syntax.

### Findings
CRITICAL
- None.

HIGH
- None.

MEDIUM
- None. The prior source-drift residue finding is closed: failed final source/hash verification
  removes only the newly exclusive-created sanitized HAR and manifest, while preserving raw input
  and operator screenshots. The regression proves no `item13-*` output survives.

LOW
- None.

No findings remain in the remediated candidate.

### Open Questions / Assumptions
- The post-merge literal Chrome attachment/operator step remains an external evidence dependency,
  not a source-review waiver.

### Recommended Tests / Validation
- Restage the remediation, run the final diff check and focused gate, then commit and proceed to
  PR/check inspection/admin merge.

### Rollout Notes
- Source-only hardening; no migration, deployment, or destructive reset.

## Review (2026-08-10 10:44:15 +0700) - system

### Reviewed
- Repo: `/Users/subhajlimanond/dev/pwa-bigdata-demo`
- Branch: `main`
- Scope: entire scored 100-point demo, Gate A2 closure items 1-6, exact-SHA evidence, and TOR provenance
- Commands Run: repo identity/status/log; PR #55 merge/check rollup; docs/rubric/runbook/coverage inspection;
  exact code/test searches; external artifact inventory; `shasum -a 256 -c SHA256SUMS`; compact JSON/HAR
  inspection; human visual review of both DevTools PNGs; detached-worktree item-1.3 revalidation; detached
  source cleanliness; Compose status/labels; focused API/harness pytest (`73 passed in 9.23s`); focused
  web incident tests (`40 passed`, with three React `act(...)` warnings); two independent read-only audits;
  official-source web search for procurement `69069355199` / `S60210000004`.
- Sources: `POC_SPEC.md`, `CLAUDE.md`, `docs/demo-runbook.md`, `docs/demo-coverage.md`,
  `docs/item-1.3-devtools-evidence.md`, `docs/DREP-PR9-PR17.md`, `Makefile`, acceptance/rehearsal/HAR
  harnesses, incident/MQTT production paths and tests, external evidence bundle
  `/Users/subhajlimanond/dev/evidence/pwa-gate-a2-117bb94-20260810/`.

### High-Level Assessment
- Current `main == origin/main == 117bb94eae449ff36ef3fb1ee3fccd28c6edc9b6`; PR #55 is merged,
  but GitHub has zero hosted checks. The protected primary checkout retains an unrelated user-owned Coding
  Log modification; the accepted runtime/evidence source is instead the clean detached worktree
  `/Users/subhajlimanond/dev/worktrees/pwa-gate-a2-postmerge.20260810` at that SHA.
- Closure items 1 (incident lifetime/order) and 2 (one bad MQTT message amid good traffic) are implemented,
  regression-tested, and exercised by three passing score-gate runs plus a passing rehearsal.
- Literal Chrome/HAR behavior for item 1.3 is strongly proven: 960 exact HTTP 200 GETs, required payload,
  `Server-Timing`, and 8.645 ms arithmetic mean. However the Headers PNG visibly contains
  `Cookie: theme=light` while the capture contract requires redaction of any visible cookie and the manifest
  attests `visually_reviewed_redacted: true`. The machine verifier cannot detect this semantic mismatch.
- Three warm score-gate runs (113s/108s/108s) and the subsequent v2 rehearsal passed at unchanged SHA;
  rehearsal timings were 583 ms footprint, 93 ms drawer, 11,913 ms model-critical, and 11,656 ms recovery.
  The rehearsal binds the nonconforming item-1.3 manifest, so the sequence ran successfully but the bundle is
  not certification-clean.
- No evidence proves a hostile second-operator run with no developer intervention. No original TOR/annex PDF
  or bilingual clause-by-clause signoff exists in the repo/evidence bundle. The 16-row/100-point rubric remains
  an internal transcription. Therefore `100/100` and final Gate A2 certification are not defensible yet.

### As-Is Pipeline Diagram
- Curated PWA roster plus clearly simulated signals -> normal Python simulator -> QoS-1 MQTT/Mosquitto ->
  API Paho subscriber/validation -> atomic ingress ledger plus Timescale telemetry or DLQ -> REST/status/history/
  impact/model endpoints and `/ws/twin` -> React pipeline/twin/predictive screens. A one-shot bad-asset publisher
  runs beside the normal simulator for item 1.5. A demo-only API director writes traceable `source='DEMO'`
  scenario rows directly to Timescale to steer deterministic Topic 2/3 transitions; scorer/model outputs then
  broadcast through the same live twin path. Acceptance runs all 16 browser checks; rehearsal drives the visible
  pressure/customer/model/recovery sequence and binds source plus item-1.3 evidence.

### Strengths
- Exact-SHA external acceptance/rehearsal evidence is checksum-valid, clean before/after, canonical-origin bound,
  and tied to the live Compose file from the detached worktree.
- Incident identity is keyed by `assetId:episodeRevision`; async impact ownership and drawer lifetime follow that
  identity, and the rehearsal clicks the visible footprint concurrently with model-critical observation.
- Item 1.5 is a one-shot MQTT/PUBACK path with exact DLQ +1 and valid committed traffic before/after; the normal
  simulator is neither recreated nor switched to an all-bad mode.
- All 16 internal rubric rows have visible implementation paths and passing browser gate coverage.

### Key Risks / Gaps (severity ordered)
CRITICAL
- None in the implemented runtime paths inspected.

HIGH
- **Gate A2 item-1.3 evidence attestation is false under its own contract.** The Headers screenshot visibly shows
  `Cookie: theme=light`, contrary to `docs/item-1.3-devtools-evidence.md:13-16`, while its manifest says the image
  was reviewed/redacted. Observable impact: an adversarial reviewer can reject the evidence bundle even though
  endpoint behavior passes. Recapture with a cookie-free dedicated profile or redact the line, regenerate hashes,
  independently review the PNG, and rerun the bound sequence.
- **No hostile second-operator/no-developer record.** `docs/demo-runbook.md:1-4` claims the runbook is runnable by
  such an operator, but capability is not execution evidence. Observable impact: judge-operability and hidden
  developer dependence remain untested. Run a predefined hostile protocol with operator/witness attestation,
  recording, transcript, deviations, and hashes.
- **No primary TOR or bilingual signoff.** `POC_SPEC.md:233-266` is not an authenticated source. Observable impact:
  exact Thai wording, weights, timing semantics, `real data`, and partial-credit rules cannot be guaranteed. Obtain
  the official document for procurement `69069355199`, hash/render/review it, and get clause-by-clause bilingual
  procurement/domain-owner signoff.

MEDIUM
- The DevTools PNG also shows a red `disconnected: Unspecified error` panel and personal browser chrome. It does
  not negate the 200/Timing proof but weakens judge presentation and privacy. Recapture in a clean profile with a
  visibly healthy application surface.
- `docs/demo-coverage.md:32-41,117-134` is stale: it still says Gate A2 lacks one-SHA evidence despite today's
  bundle. Update only after the bundle is certification-clean; keep human/TOR gates separate from machine Gate A2.
- The focused impact suite passes but emits three unwrapped React state-update warnings in T7h. Clean up the test
  so real async regressions cannot hide in warning noise.
- The 27 MB raw HAR remains outside the final bundle although the runbook calls for deletion after successful
  verification. It may retain sensitive data. Remove it securely only with explicit authorization after replacement
  evidence is certified.

LOW
- PR #55 has no hosted checks. Local evidence is substantial, but a future candidate should publish small required
  hosted gates or a signed evidence attestation so reviewers do not rely only on an operator host.

### Drift Matrix
| Intended | Implemented/current evidence | Impact | Fix direction |
|---|---|---|---|
| Cookie/session-free readable Headers PNG | Visible `Cookie: theme=light`; manifest attests redacted | Bundle can be rejected | Recapture/redact and dual-review |
| One final exact-SHA certified sequence | Correct order/SHA, but rehearsal binds nonconforming PNG manifest | Execution pass is not clean certification | Replace manifest, rerun 3x then rehearsal |
| Second operator, no developer present | Runbook capability only | Operational independence unproven | Hostile witnessed run |
| Primary Thai TOR controls rubric | Internal English-heavy transcription only | Score/semantics unverified | Acquire/hash PDF and bilingual signoff |
| Readiness docs reflect current truth | Coverage still says one-SHA bundle absent | Operators may report stale status | Reconcile after clean closure |
| Silent, deterministic focused tests | T7h emits three React `act(...)` warnings | Warning noise can mask regressions | Await/act-wrap updates and fail on warnings |

### Nit-Picks / Nitty Gritty
- The current primary worktree is intentionally not acceptance-clean because of a preserved user Coding Log edit;
  never use it to replace the clean detached-worktree evidence.
- The evidence SHA-256 list validates artifact integrity after capture, but it is unsigned and remains trusted-host
  evidence. Record operator/witness identities and optionally sign the top-level checksum file.
- Keep the demo director's direct-Timescale Topic 2/3 provenance explicit; do not imply those injected values crossed
  MQTT or came from production PWA telemetry.

### Tactical Improvements (1-3 days)
1. Recreate item-1.3 Headers/Timing screenshots in a dedicated clean Chrome profile; done when no cookie/token/session,
   personal chrome, or red application error is visible and two reviewers sign the image review.
2. Regenerate/revalidate the sanitized HAR/manifest and checksum list; done when all hashes pass and the raw HAR is
   removed with authorization after replacement certification.
3. Rerun external `demo-acceptance-3x` then manifest-bound `demo-rehearsal` at unchanged `117bb94`; done when all
   source snapshots, Compose identity, timestamps, filenames, and hashes reconcile and both records pass.
4. Execute the hostile second-operator protocol; done when a non-developer completes the runbook without intervention,
   an observer signs the no-intervention/deviation record, and recording/transcript/checksums are retained externally.
5. Clean T7h's React warnings and make focused test output warning-free; done when the same 40 tests pass silently.
6. Reconcile `docs/demo-coverage.md`; done when it separately reports machine Gate A2, hostile rehearsal, primary TOR,
   bilingual signoff, and cold/GIS optionality without collapsing them into one claim.

### Strategic Improvements (1-6 weeks)
1. Build a primary-TOR evidence ledger: authoritative URL/retrieval receipt -> immutable PDF/hash -> page render review ->
   Thai clause -> reviewed English translation -> rubric row/points -> evidence predicate -> signer. Roll out as a
   documentation-only gate first; change code only when a signed interpretation differs.
2. Add a signed release-evidence index for each candidate SHA covering hosted checks, manifests, operator/witness
   attestations, source/runtime identity, and cryptographic hashes. Pilot locally, then make the small hosted checks
   required before future PR merges.
3. Add an operator acceptance pack generator that never claims human review automatically: it should index artifacts,
   reserve explicit manual signoff fields, validate chronology/SHA, and fail closed on missing signatures.

### Big Architectural Changes (only if justified)
- None justified for scoring closure. The remaining blockers are evidence governance, independent operation, and primary
  requirements provenance; a runtime redesign would add risk without closing them.

### Open Questions / Assumptions
- The 16-row table is evaluated as the current internal rubric only; no official partial-credit policy was found.
- Warm acceptance is the authorized final run mode here. A true cold run remains separate and destructive; no fresh
  `CONFIRM_VOLUME_RESET=1` authorization was given or used.
- The visible `theme=light` cookie is likely non-secret, but the repository contract says redact if *any* cookie is
  visible; this review applies the written contract literally.
- Current honest claim: `16/16 implemented; exact-SHA warm score gate and rehearsal executed successfully; Gate A2
  certification, hostile operator acceptance, and primary-TOR signoff remain open.`

## Implementation (2026-08-10 11:13:57 +0700) - detailed 1.x/2.x/3.x scoring playbooks

### Goal and scope
- Branch: `docs/scoring-item-playbooks`, isolated worktree based on refreshed
  `origin/main == 117bb94eae449ff36ef3fb1ee3fccd28c6edc9b6`.
- Updated the existing `docs/demo-runbook.md` in place; no competing playbook was created.
- Added a detailed, second-operator-ready section for all 16 internally transcribed scoring rows.
  Each section contains prerequisites, operator steps, narration, visible proof, exact pass/fail
  predicates, reset/recovery, retained evidence, common failures, and a hostile-judge challenge.
- Kept the compact topic tables as the live-demo index and corrected the automated-gate wording so
  it does not substitute for literal DevTools/IDE/Swagger evidence, independent operation, or
  primary-TOR interpretation.

### Discovery and delegated support
- Auggie could not be bounded through an available interface, so the required fallback used direct
  reads plus exact-string searches across `POC_SPEC.md`, the runbook/coverage/E2E docs, all topic and
  scenario Playwright specs, Make/demo scripts, feedback schema/route, and evidence-doc tests.
- One read-only `terra_support` audit independently mapped gaps for all 16 criteria. It made no edits
  and did not run lifecycle operations. Its findings were integrated only after primary inspection.

### TDD contract
- File: `api/tests/test_evidence_docs.py`.
- Test: `test_runbook_has_a_complete_operator_playbook_for_every_scored_item`.
- First attempted command used the worktree-local `api/.venv` and failed setup because isolated
  worktrees do not contain that ignored environment; it was not accepted as RED.
- Exact RED command:
  `/Users/subhajlimanond/dev/pwa-bigdata-demo/api/.venv/bin/pytest -q api/tests/test_evidence_docs.py -k complete_operator_playbook`
- Expected RED: no ordered `### Playbook 1.1` through `3.6` sections existed; pytest reported
  `headings == []` against the 16-row/100-point expected list.
- Exact GREEN command: the same command after documentation implementation -> `1 passed,
  12 deselected in 0.01s`.
- First full evidence-doc run found a legitimate existing honesty-rail failure because the new prose
  placed `real` close to `customer`; wording was corrected to avoid any positive-real-customer
  ambiguity. Full rerun -> `13 passed in 0.02s`.

### Files changed and why
- `docs/demo-runbook.md`: 16 complete playbooks plus honest automated-evidence boundary.
- `api/tests/test_evidence_docs.py`: ordered/point-total/field-completeness and criterion-specific
  proof/provenance regression contract.
- Current Coding Log: preserved the immediately preceding system review and recorded this slice.

### Wiring verification
| Component | Non-test call site | Registration/config load | Schema/contract match |
|---|---|---|---|
| Detailed scoring playbooks | `docs/demo-runbook.md` is the operator entrypoint named by `Makefile`, coverage, and E2E README | Existing repo documentation path; no runtime registration | Headings/points match `POC_SPEC.md` 1.1-3.6 and sum to 100 |
| Documentation contract | `api/tests/test_evidence_docs.py` reads the real runbook | Collected by the existing API pytest suite | Requires all ten fields and item-specific evidence phrases |

### Behavior and risk notes
- Documentation-only: no application/runtime behavior, schema, migration, API, environment variable,
  Docker volume, or evidence artifact changed.
- Item 1.3 playbook explicitly fails visible cookies/personal chrome/unhealthy error surfaces and
  requires independent screenshot review; it does not certify the existing nonconforming PNG.
- Demo-director Topic 2/3 provenance remains explicit (`source='DEMO'`, direct Timescale, not MQTT).
- Cold reset remains separately authorized and destructive; it was not run.

### QCHECK and remediation (2026-08-10 11:26:32 +0700)
- Independent read-only QCHECK reported two MEDIUM findings and one LOW finding; no CRITICAL or
  HIGH finding remained after the initial cleanup correction.
- RESOLVED — item 1.2 no longer treats the fast `make demo-reconnect` restart as sufficient visual
  proof. The primary hostile procedure now uses explicit stop -> observe the same DOM down/pending
  -> start -> connected plus committed growth, with the script described as corroboration only.
- RESOLVED — added a top-level hostile second-operator protocol with independent roles, developer
  absence/unreachability, stop conditions, all-16 execution, recovery/deviation logging, evidence
  checksums, and a dual-signed `hostile-rehearsal/v1` record template.
- RESOLVED — item 3.4 now generates a timestamp-plus-PID marker and requires a zero-row preflight.
  It preserves the inserted evidence row by default; exact-marker DELETE is optional only on an
  explicitly preauthorized disposable database and is not a scoring predicate.
- During command validation, the first documented psql form using `-v` plus `:'marker'` under
  `psql -c` failed with a syntax error. The runbook was corrected to expand the controlled generated
  marker in the shell. A read-only literal replay returned count `0` and made no database change.

### Final quality gates
- Documentation contract: `13 passed`; the affected playbook test then passed three consecutive
  runs (`1 passed, 12 deselected` each) after the final contract changes.
- API: `606 passed in 281.47s`; Ruff clean; mypy clean (`65 source files`).
- Simulator: `48 passed in 13.44s`; Ruff clean; mypy clean (`15 source files`).
- ML: `46 passed, 4 skipped in 7.28s`; Ruff clean; mypy clean (`13 source files`).
- Web (unchanged source, dependency-bearing primary checkout at the same base SHA): Vitest
  `77 files / 687 tests passed`; ESLint clean; TypeScript clean; production Vite build and GIS
  chunk isolation verification passed. Existing React `act(...)`, jsdom navigation, Node
  localStorage, dynamic-import, and large-chunk warnings remain non-fatal baseline noise.
- `git diff --check` passed. The deliberately broad root-level pytest/mypy invocations were not
  accepted as gates because this multi-package repo has duplicate `tests` modules and per-package
  import/config roots; the documented package-scoped commands above are authoritative and green.
- No runtime score gate, evidence recapture, hostile human rehearsal, cold reset, or TOR signoff was
  claimed or performed by this documentation slice.

## Review (2026-08-10 11:27:28 +0700) - working-tree

### Reviewed
- Repo: `/Users/subhajlimanond/dev/worktrees/pwa-scoring-item-playbooks.20260810`
- Branch: `docs/scoring-item-playbooks`
- Scope: staged working tree based on `117bb94eae44`
- Commands Run: staged status/stat/check; targeted staged test diff; exact heading/field/provenance
  searches; complete playbook contract three times; full package-scoped pytest/Ruff/mypy gates;
  web Vitest/ESLint/TypeScript/build; read-only literal feedback marker SQL replay.

### Findings
CRITICAL
- None.

HIGH
- None.

MEDIUM
- None. The preceding independent QCHECK findings are resolved in the reviewed candidate: item 1.2
  uses observable stop/observe/start proof, item 3.4 is collision-checked and preserve-by-default,
  and the hostile independent rehearsal now has an explicit signed protocol.

LOW
- None.

No findings remain in the reviewed documentation/test candidate.

### Open Questions / Assumptions
- The 16 scoring rows and weights remain the repository's internal transcription until the original
  TOR is obtained, authenticated, translated, and signed clause by clause.
- A runnable hostile protocol is not proof that the second-operator rehearsal happened. The existing
  item-1.3 screenshots also remain nonconforming under their cookie/red-error cleanliness contract.

### Recommended Tests / Validation
- Commit the reviewed files, inspect the PR and hosted-check state, merge normally, and verify the
  documentation contract at the landed SHA.
- Separately recapture literal item-1.3 evidence and run external acceptance 3x then rehearsal at one
  unchanged landed SHA; execute and sign the hostile human protocol; complete primary-TOR signoff.

### Rollout Notes
- Documentation and a static regression test only; no runtime deployment, migration, reset, or
  compatibility change. Exact-SHA external evidence must be recaptured after the final merge SHA.

## Implementation (2026-08-10 12:51:49 +0700) - one-command POC readiness

### Goal and scope
- Branch: `feat/demo-poc-ready`, isolated worktree based on
  `origin/main == 04a08c1724e8ddd8a7826b5191399103236635aa`.
- Combined runbook Step 0 and former Step 0b into one operator command: `make demo-poc`.
- The command is warm and non-destructive. It runs full preflight, resets the director to an exact
  normal P-2 run, restarts the normal simulator under a fresh traceable run ID, and prints POC URLs
  only after that exact source-`MQTT` run has committed telemetry and P-2 is observably normal.

### Discovery and TDD
- Auggie could not be bounded through an available interface; fallback used targeted inspection of
  the Makefile, runbook, preflight/scenario scripts, pipeline status/DB paths, simulator RUN_ID
  wiring, scenario transition E2E, and adjacent shell/harness tests.
- Primary RED contract:
  `/Users/subhajlimanond/dev/pwa-bigdata-demo/api/.venv/bin/pytest -q api/tests/test_demo_poc_script.py -k combined_poc_command`
  failed because `scripts/demo-poc.sh` did not exist.
- First GREEN provided the Make target, wrapper, merged Step 0 documentation, strict normal reset,
  normal-health wait, and fail-closed tests.
- Independent QCHECK then exposed three accepted RED refinements rather than waivers:
  1. DB-wide telemetry growth could be unrelated to MQTT;
  2. the reported active director run could differ from the normal reset response;
  3. independent received/commit growth could be two different deliveries across a queued message.
- The final contract assigns the restarted simulator a fresh `poc-ready-*` RUN_ID and queries
  `GET /api/pipeline/status?mqtt_run_id=<exact-run>`. The DB count is constrained by both
  `source='MQTT'` and that run ID. Older queued deliveries and DEMO/BACKFILL writes cannot satisfy
  readiness. Director GET status must equal the validated normal POST run ID exactly.

### Files changed and why
- `Makefile`: registers `demo-poc` as the one-command operator entry point.
- `scripts/demo-poc.sh`: fail-closed orchestration, exact run correlation, safe diagnostics, URLs.
- `scripts/demo-scenario.sh`: optional strict director response validation and pinned simulator ID.
- `api/app/db.py`: source-and-run-scoped MQTT telemetry count.
- `api/app/routes/pipeline.py`: optional `mqtt_run_id` readiness probe on the existing status route.
- `api/tests/test_demo_poc_script.py`: shell behavior, hostile false-positive, strict-response tests.
- `api/tests/test_pipeline_e2e.py`: live route-to-MQTT-to-Timescale scoped-count assertion.
- `docs/demo-runbook.md`: Step 0/0b combined around the literal `make demo-poc` command.

### Wiring verification
| Component | Non-test call site | Registration/config load | Schema/contract match |
|---|---|---|---|
| `demo-poc` target | operator invokes `make demo-poc` | `Makefile` executes `scripts/demo-poc.sh` | runbook Step 0 names the exact target and terminal predicate |
| POC wrapper | delegates preflight and strict `demo-scenario.sh normal` | inherits canonical Compose/API/WEB settings from the existing scripts | requires exact director run, normal health, connected pipeline, scoped MQTT commit |
| pinned simulator run | `demo-scenario.sh` passes `RUN_ID` into Compose simulator | `infra/docker-compose.yml` forwards `RUN_ID`; `SimSettings` honors nonblank IDs | telemetry envelopes persist the same run ID through MQTT ingestion |
| scoped MQTT probe | `/api/pipeline/status?mqtt_run_id=...` | existing pipeline router remains registered in FastAPI | SQL filters `telemetry.source='MQTT' AND run_id=%s` |

### Runtime and final gates
- Literal live command passed after final hardening:
  `COMPOSE_PROGRESS=plain make demo-poc` -> preflight `✓ DEMO READY`, director
  `demo-normal-c5a166fc`, fresh simulator `poc-ready-20260810T054607Z-89894`, exactly scoped
  committed telemetry `7`, then `✓ POC READY` and all operator URLs.
- Full API: `618 passed in 301.98s`; Ruff clean; mypy clean (`66 source files`).
- Final affected shell contract: `12 passed` three consecutive runs.
- Live scoped pipeline integration: `1 passed, 6 deselected`; adjacent evidence/acceptance slice
  previously passed `53` tests; Bash syntax and `git diff --check` passed.
- `shellcheck` was unavailable; Bash syntax plus behavioral subprocess tests cover the changed shell.
- Independent QCHECK final re-review: no remaining findings.

### Behavior and risk notes
- `POC READY` is not a cold-start claim and never removes volumes. True cold still requires the
  separate explicit `CONFIRM_VOLUME_RESET=1` authorization.
- No scored fault is triggered automatically; the operator starts the arc on `/operations`.
- The new optional status query is read-only and backward compatible; callers omitting
  `mqtt_run_id` receive the existing status shape. No schema migration is required.
- Running preflight rebuilds/recreates the Compose services by existing design. Final external
  acceptance evidence must still be captured at the later merged SHA; this runtime rehearsal is
  implementation verification, not Gate A2 certification.

## Formal g-check (2026-08-10 12:54:26 +0700) - one-command POC readiness

### Review scope and evidence
- Reviewed the complete staged candidate against `origin/main`, including the Make target, shell
  orchestration, strict director reset, API/DB readiness probe, integration contract, operator
  documentation, and all new regression tests.
- Reconciled the implementation with the live `make demo-poc` result, three consecutive affected
  test passes, the full 618-test API suite, scoped live pipeline integration, Ruff, mypy, Bash
  syntax, and staged diff hygiene.
- The independent QCHECK findings were resolved in code and tests: readiness is correlated to the
  exact director response and a newly assigned MQTT producer run whose source-`MQTT` telemetry is
  committed in the database.

### Findings
CRITICAL
- None.

HIGH
- None.

MEDIUM
- None.

LOW
- None.

### Residual boundaries
- `make demo-poc` is intentionally a warm, non-destructive readiness command. It does not replace
  the explicitly authorized cold volume-reset procedure.
- Its live pass proves the combined POC entry point, not Gate A2 certification. Literal browser
  evidence, same-SHA external acceptance/rehearsal, hostile second-operator execution, and the
  authenticated bilingual TOR signoff remain separately governed evidence obligations.

### Disposition
- PASS. No review findings block commit or normal PR lifecycle.
