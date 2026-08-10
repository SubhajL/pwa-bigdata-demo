# Demo Runbook — the scored ผนวก ๑๓ demonstration (slice S-D)

A second operator can run the whole scored demo from this page, with no developer present. Every
row maps a scored item to **how to trigger it → where to look → what to expect → how to reset**.

**URLs** (compose defaults): frontend `http://localhost:5173` · API `http://localhost:8000` ·
Swagger `http://localhost:8000/docs`.

---

## 0. Stack readiness (once, ~2–3 min)

```bash
make demo-preflight          # brings the stack up, waits healthy, checks every scored surface
```
It must end with **`✓ DEMO READY`**. If not, it prints which surface failed. Preflight warms
the **existing** stack — volumes are preserved, so it is not a cold start by itself. A **true
cold start** (fresh volumes → re-seed → re-backfill) is
`make demo-down CONFIRM_VOLUME_RESET=1` **then** `make demo-preflight` — the confirmation is
required because that step destroys the database volumes. To run the whole automated gate instead (all 16 items in a real
browser): `make demo-e2e`.

Reset the fault mode any time with `make demo-scenario MODE=normal`.

---

## 0b. The demo director — สาธิตเหตุการณ์ (P0, landed 2026-08-03)

The simulator round-robins all 238 devices (~48 s per device), so a fault used to take up to
a minute to become visible. The **demo-scenario API** injects it for **P-2 on command**
instead — from the twin screen or curl — and the transitions land in seconds:

* On **ศูนย์ควบคุม SCADA** (`/operations`), the **สาธิตเหตุการณ์** card (SIMULATED-badged,
  right column) has four buttons: **จำลองแรงดันตก** (pressure drop → items 2.2/2.3/2.4/3.3
  from one click), **จำลองอุปกรณ์เสื่อมสภาพ** (vibration anomaly),
  **จำลองลูกปืนร้อนผิดปกติ** (hot-bearing anomaly on a healthy baseline — the SECOND induced
  cause item 3.6's root-cause variation is proven with), and **คืนสู่สภาวะปกติ**
  (recovery). The card shows the active **run_id**; every injected telemetry row in the
  database carries it with `source='DEMO'`.
* Same thing over HTTP:
  `curl -X POST localhost:8000/api/demo/scenario -H 'content-type: application/json' -d '{"mode":"pressure_drop","target":"P-2"}'`
* What a fault does: one below-band reading flips P-2's symbol to **เฝ้าระวัง instantly**
  (band path, at most `warning` by design), and the 24-h feature window is steered onto a
  worn trajectory so the **real model** scores P-2 **critical (health ≈ 32) within one
  scoring cycle** — red symbol ≤ 30 s, the honest item-3.3 chain. **คืนสู่สภาวะปกติ**
  steers the window healthy again: recovery is likewise model-driven, ≤ 30 s.
* Gated by `DEMO_CONTROLS=1` (set only in `infra/docker-compose.yml`); anywhere else the
  endpoint answers 403 and the card does not render. Injections preserve the conservation
  invariant (paired ledger rows) and never touch MQTT/BACKFILL rows.
  **Honesty note — what the director actually does:** its rows are inserted directly into
  the database (`api/app/demo.py`); they do **not** traverse the MQTT consumer. Telemetry
  scenarios steer the same tables the real model scores (pairs stamped `source='DEMO'`,
  swept by **คืนสู่สภาวะปกติ**), and each one also lays a **fresh power/flow pair at
  `now`** so the item-2.3 SEC derivation is computable the moment you click P-2 (the live
  simulator's one-signal-per-visit rotation otherwise leaves the newest pair too far
  apart ~40% of the time). Item 1.5 is deliberately not a director/API mode. Its sole
  trigger is `make demo-scenario MODE=bad_asset`: a one-shot MQTT publisher emits one
  identified invalid-Asset-ID envelope while the normal simulator remains connected.
  **Accepted exposure:** on the demo stack the API port (8000) is host-published and the
  control is unauthenticated, like every other write surface of this local demo
  (feedback, DLQ browsing). Do not enable `DEMO_CONTROLS` on anything network-shared.

This retires the cold-start timing constraint below: on a warm stack, press
**คืนสู่สภาวะปกติ** then **จำลองแรงดันตก** and demonstrate the whole twin arc on cue.

---

## Topic ๑ — Real-time Data Pipeline (35 pts) · screen: **คุณภาพข้อมูล** (`/pipeline`)

| # | Trigger | Where to look | Expect | Reset |
|---|---|---|---|---|
| 1.1 (5) | (always on) | `/pipeline` → connection pill + throughput KPI | pill **CONNECTED**, msg/s > 0 and rising | — |
| 1.2 (5) | `make demo-reconnect` (restarts broker) | terminal + `/pipeline` connection pill | script prints **reconnected AND committed ingest resumed … ≤ 30s** (typically ~1–2s); pill drops then returns CONNECTED | auto |
| 1.3 (5) | open Google Chrome DevTools → **Network**, filter `latest`, reload `/pipeline`; follow `docs/item-1.3-devtools-evidence.md` | exact `/api/telemetry/P-2/latest` rows → **Headers** + **Timing** + `Server-Timing: db;dur=…`; sanitized HAR and two readable screenshots | at least five HTTP 200 GETs; arithmetic mean **≤ 500 ms**; required response fields; post-redaction hashes pass | — |
| 1.4 (10) | — | `scripts/show-hypertable.sql` (below) + `/pipeline` retrieval panel; `make demo-preflight` prints the catalog line | hypertable confirmed from the TimescaleDB catalog; 15-min range returns ordered rows | — |
| 1.5 (10) | Note the rising committed-row KPI, then run `make demo-scenario MODE=bad_asset` once | `/pipeline` → committed rows, DLQ table, Run ID, conservation | terminal prints the one-shot run/message IDs; **DLQ total grows by exactly 1** and that Run ID/unknown-ID row appears without refresh; committed valid rows keep rising before and after because the normal publisher was never recreated | none |

**Item 1.4 SQL** (run in a second terminal):
```bash
docker compose --file infra/docker-compose.yml --project-name pwa-demo exec -T timescaledb psql -U pwa -d pwa -f - < scripts/show-hypertable.sql
```
Shows `telemetry` is a TimescaleDB hypertable (with chunks) and a bounded time-range read returns
ordered rows.

---

## Topic ๒ — Real-time Digital Twin (35 pts) · screen: **ศูนย์ควบคุม SCADA** (`/operations`)

| # | Trigger | Where to look | Expect | Reset |
|---|---|---|---|---|
| 2.1 (5) | click the **ขยายเข้า / ออก** zoom buttons | the SVG schematic | it scales crisply (vector, `viewBox` changes; never blurs) | reset-view button |
| 2.2 (5) | (live) | device symbols update from the socket | statuses match the live model, no page refresh needed | — |
| 2.3 (10) | press **จำลองอุปกรณ์เสื่อมสภาพ** (§0b), then click pump **P-2** | its symbol shape + the SEC card | shape-coded status (not colour alone); **SEC in kWh/m³ with its derivation** (กำลังไฟฟ้า ÷ อัตราการไหล, timestamps, pair skew) + SIMULATED marker — the injection lays a fresh pair so the value is computable on cue, and the card refreshes as the status changes; with no recent scenario the live pair can honestly read "—" | **คืนสู่สภาวะปกติ** |
| 2.4 (10) | trigger a drop (§0b), then click the **พื้นที่แรงดันต่ำจำลอง** footprint (or a highlighted pipe) | the affected-customer **drawer** | exactly **200 ราย** (SIMULATED IMPACT, 140 / 35 / 25 mix), 25-row pages (8 pages), a type filter that never changes the 200 headline, and a row's synthetic account / meter / type / scenario address + **12** monthly readings | trigger **normal** — the footprint clears and the drawer closes |
| 2.5 (5) | open the repo in the IDE | `web/src/features/twin/twin.config.ts` + `DeviceSymbol.tsx`, `PipeEdge.tsx`, `ProcessSchematic.tsx` | one config file + ≥ 3 components | — |

> **✔ Demo-data tuning (2.2 / 2.4), PR-7 — landed 2026-08-01.** Pump **P-2 now backfills to
> `critical`** (health ≈ 32, still declining and PRE-failure — a "predicted to fail" case, not an
> already-failed one; `scripts/backfill_history.py::DEMO_WEAR_OVERRIDE`), so the twin colours it
> **red** and it ranks #1 on the worklist — a clean red device for items 2.2 / 2.3 / 3.3. And
> `pressure_drop` measurably drives pressure **below the 2.0 low band**
> (`simulator/tests/test_pressure_drop.py`), so `make demo-scenario MODE=pressure_drop` highlights
> `PIPE-P2-TANK` and lists affected customers (2.4). A single below-band reading classifies at most as
> `warning` by design (`api/app/bands.py`); the red symbol is the health path, not the band path.
>
> **⚠ Cold-start matters — unless you use the demo director (§0b).** The live scoring window
> averages every reading in a clock-hour, so the *backfilled* P-2 reads red only near a true cold
> start. On a warm stack, either run **`make demo-down CONFIRM_VOLUME_RESET=1`** then
> **`make demo-preflight`**, or simply
> press **จำลองแรงดันตก** on the twin (§0b) — it steers the window deterministically at any stack age.

> **Affected customers (2.4) — the 200-account Map Ta Phut set (PR-I).** The seed now lands exactly
> **200 SIMULATED** Map Ta Phut / Ban Chang service accounts (140 / 35 / 25 type mix, 2,400 monthly
> readings) in place of the five Samut Sakhon rows — 120 on the first service node and 80 on the
> last, so the upstream corridor impacts all 200 and the last leg 80. PR-I lands the BACKEND dark:
> the enriched impact response, the customer-detail route (`GET /api/twin/customers/{id}`), and the
> impact-zone route are all gated behind `MTP_CUSTOMER_IMPACT_ENABLED`; the application default is
> **off** (a non-demo deploy stays dark and the impact card shows the 200 as a basic list).
>
> **✔ Clickable low-pressure experience (2.4), PR-J — landed.** The **demo compose enables**
> `MTP_CUSTOMER_IMPACT_ENABLED=1` by default (the customer-profile readiness contract is met), so
> the scored surface is the click-through journey: a drop paints a non-colour-only
> `พื้นที่แรงดันต่ำจำลอง` footprint + a highlighted pipe; clicking either opens ONE drawer of exactly
> **200** (SIMULATED IMPACT, 140 / 35 / 25) with 25-row/8-page pagination, a type filter that keeps
> the 200 headline, and a row's synthetic account detail + **12** monthly readings; `normal` clears
> the footprint and closes the drawer. `PIPE_GIS_ENABLED` (the real Rayong basemap) stays off unless
> the local bundle is built — the footprint itself does not need it. The journey is browser-proven
> on one `/operations` DOM by `e2e/tests/scenario-transitions.spec.ts` (and, on a GIS-enabled stack,
> `topic2-gis.spec.ts`). Provenance and privacy: `docs/data/map-ta-phut-customer-profile.md`.

### Optional GIS view — แผนที่ GIS มาบตาพุด (PR-H, ships DARK)

The `/operations` screen carries a second tab, **แผนที่ GIS มาบตาพุด**: real Rayong pipe
geometry (MapLibre canvas, 19-feature Map Ta Phut focus) synchronized to the same live
scenario state, with a field-level provenance legend — pipe lines/attributes are **REAL**
(from the delivered shapefile), the `0.54 kWh/m³` figure is an **OFFICIAL** East Water
2025 system-wide reference (context only, never a station value or target), and device
status, the P-2 placement/pipe binding, and customer impact remain **SIMULATED**.

It is OFF by default and stays off for judged runs until data-owner permission is
recorded in `docs/data/pipe-ry-provenance.md`; the tab then shows an explicit
"ยังไม่เปิดใช้งาน" notice and the logical schematic loses nothing. To rehearse locally,
obtain the independently approved source fingerprint, run
`make gis-build GIS_SOURCE='<path>/PIPE RY.shp' GIS_APPROVED_SOURCE_FINGERPRINT='<sha256>'`,
record the printed `bundle_sha256` through the external bundle-review record, then start
the stack with `PIPE_GIS_ENABLED=1 PIPE_GIS_APPROVED_SOURCE_FINGERPRINT='<same source
sha256>' PIPE_GIS_APPROVED_BUNDLE_SHA256='<approved bundle sha256>'`. A missing, mismatched, or
hash-drifted bundle fails closed (503 + explicit unavailable state) — the map never
substitutes synthetic lines.

---

## Topic ๓ — AI Predictive Maintenance (30 pts) · screen: **การพยากรณ์** (`/predictive`)

| # | Trigger | Where to look | Expect | Reset |
|---|---|---|---|---|
| 3.1 (5) | Run `docker compose --file infra/docker-compose.yml --project-name pwa-demo exec -T api sha256sum /srv/artifacts/model.pkl` | Trained-Model card → **Artifact SHA-256 · model.pkl** | **Ridge**, `alpha`, StandardScaler, MAE **≪** baseline, and all **64** visible digest characters exactly match `sha256sum` | — |
| 3.2 (5) | — | Health Score บนชุดข้อมูล 2 ชุด | Dataset A (healthy) **≫** Dataset B (degraded) — e.g. 99.5 vs 30.1 | — |
| 3.3 (5) | — | a device's health status ↔ its twin symbol | the twin reflects the model's health (bound ≤ 30s, measured in `api/tests/test_scoring_cycle.py`) | — |
| 3.4 (5) | Swagger `/docs` → `POST /api/feedback` → **Try it out**, or the on-screen form → **ส่งผลการตรวจสอบ** | the ack | **200** with `stored: true` + an `id` (proof it persisted) | — |
| 3.5 (5) | — | Health & PTTF worklist | ranked worst-health first, rank 1..n | — |
| 3.6 (5) | **จำลองอุปกรณ์เสื่อมสภาพ**, click P-2 on the worklist, then **จำลองลูกปืนร้อนผิดปกติ** and re-select | Root-Cause bars | named signals, largest \|contribution\| first — and the TOP cause follows the induced fault: Vibration under the vibration anomaly, Bearing temperature under the hot-bearing anomaly | **คืนสู่สภาวะปกติ** |

---

## Automated verification (the gate)

```bash
make demo-e2e     # runs all 16 items in a real browser against the live stack (~1 min)
```
Green = every scored behaviour is demonstrable. Spec ids map 1:1 to the rows above
(`e2e/tests/topic{1,2,3}-*.spec.ts`); the demo-director transition arc of §0b is verified by
`e2e/tests/scenario-transitions.spec.ts`. See `e2e/README.md`.

## Gate A1 acceptance and Gate A2 exact-SHA closure

Source changes must be reviewed and merged before final evidence is captured. A PR merge creates a
new SHA, so pre-merge DevTools, acceptance, or rehearsal output cannot certify the merged commit.
Use the nine-stage closure order in `docs/item-1.3-devtools-evidence.md`: merge and land first;
then rebuild a detached merged-SHA runtime, capture literal Chrome evidence, and run both warm
gates into the same absolute external directory.

```bash
git fetch --prune origin
git status --porcelain                         # must print nothing
test "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)"
EVIDENCE_DIR=/absolute/path/outside/worktree make demo-acceptance-3x
EVIDENCE_DIR=/absolute/path/outside/worktree \
  ITEM13_EVIDENCE_MANIFEST=/absolute/path/outside/worktree/item13-...-manifest.json \
  make demo-rehearsal
# Separate destructive authorization only:
EVIDENCE_DIR=/absolute/path/outside/worktree make demo-e2e-cold CONFIRM_VOLUME_RESET=1
```

Production acceptance refreshes `origin/main` itself and refuses before any reset, score gate, or
manifest unless the checkout is clean, **HEAD == origin/main**, and `EVIDENCE_DIR` resolves
outside the worktree. It allowlists this repository's canonical GitHub HTTPS/SSH `origin`, ignores
inherited Git repository-selection variables, pins the score gate to `/usr/bin/make`, and refuses
a non-candidate Compose file, a project other than `pwa-demo`, or non-canonical API/web endpoints.
The external directory is intentional: creating evidence inside the candidate would dirty the
source whose identity the run is meant to prove.

`demo-rehearsal` independently allowlists the canonical origin, fetches `origin/main` before
preflight, requires clean `HEAD == origin/main`, and repeats those checks afterward. It refuses a
missing, relative, in-worktree, or symlink-aliased `EVIDENCE_DIR`. Its `demo-rehearsal/v2` archive
contains trusted source-before/source-after snapshots plus the revalidated item-1.3 manifest
filename, runtime URL, and SHA-256. It becomes `invalid` if source or remote truth changes during
the browser sequence.

The `demo-acceptance/v2` manifest binds `source_before` and `source_after` (SHA,
`origin/main`, verified origin URL, and cleanliness), the trusted Git executable and
remote-verification result, exact `compose` file/project and API/web endpoint identity, warm/cold mode, the resolved gate
executable, served `artifact_sha256`, TimescaleDB chunk count, and every run exit and duration.
Runtime probes, a second remote refresh, and the second source snapshot happen after the score
gate. Source or ref drift writes `result: invalid` with `failure_reason`, exits 2, and never
prints ACCEPTED; a normal gate failure writes `result: failed` and exits 1.

**Destruction is fail-closed.** Volume removal exists in exactly one place —
`scripts/lib/volume-reset.sh` — and both `make demo-down` and `make demo-e2e-cold` route through
it. For cold acceptance, `demo-acceptance.sh` calls that guarded reset itself and then runs the
score gate in the **same execution**. No externally writable file or token can convert a warm
stack into cold evidence. Without `CONFIRM_VOLUME_RESET=1` exactly, no Docker command runs.

`DEMO_E2E_CMD` is refused outside `ACCEPTANCE_TEST_MODE=1` (exactly `1`). Test mode skips
production source enforcement and destruction, and its manifests use
`demo-acceptance/v2-test` plus `test_mode: true`, so contract-test output is not Gate A1 evidence.
`API_BASE`, `WEB_BASE`, `COMPOSE_FILE_PATH`, and `COMPOSE_PROJECT_NAME` remain useful for direct
rehearsal, but production acceptance refuses their non-canonical values so one stack cannot be
used as evidence for another.

**What the manifest does and does not authenticate.** It records the exact SHA, the gate command
and resolved executable, and post-gate runtime provenance. The runner strips
`MAKEFLAGS`/`MFLAGS`/`MAKELEVEL`/`MAKEOVERRIDES`, so inherited make control flags cannot forge a
pass. It also uses a minimal Git environment so `GIT_DIR`, `GIT_WORK_TREE`, index/config/object
overrides, and related inherited variables cannot redirect source checks. It is evidence from a
trusted operator machine; it is not signed and does not attest the host toolchain.

**Evidence conventions:** do not modify the candidate during the run. After the runner exits,
record the external manifest path and exact filename beside the claimed counts. A count with no
retained manifest is an assertion, not evidence. The harness is behaviorally tested in
`api/tests/test_acceptance_harness.py`, including source drift, same-execution cold reset,
remote freshness and origin substitution, poisoned Git/PATH contexts, stack/endpoint identity,
failure propagation, and the five-case provenance matrix.
