# Demo Runbook — the scored ผนวก ๑๓ demonstration (slice S-D)

This page is designed so a second operator can run the whole scored demo with no developer present.
Every row maps a scored item to **how to trigger it → where to look → what to expect → how to
reset**. That design claim becomes acceptance evidence only after an independent hostile rehearsal
is executed and retained; the runbook by itself is not a no-intervention attestation.

**URLs** (compose defaults): frontend `http://localhost:5173` · API `http://localhost:8000` ·
Swagger `http://localhost:8000/docs`.

---

## 0. One-command POC readiness + demo director (once, ~2–3 min)

```bash
make demo-poc                # preflight + normal director baseline + fresh committed traffic
```
It must end with **`✓ POC READY`**. It brings the stack up, checks every scored surface, strictly
resets the P-2 demo director to normal, correlates the active run ID to that exact reset, assigns the
normal simulator a fresh traceable run ID, and waits for a source-`MQTT` committed row from that
exact run. It does not trigger
a scored fault. If it fails, use `make demo-preflight` for the
surface-by-surface diagnosis; never continue from a partial readiness result.

This command warms the **existing** stack — volumes are preserved, so it is not a cold start. A **true
cold start** (fresh volumes → re-seed → re-backfill) is
`make demo-down CONFIRM_VOLUME_RESET=1` **then** `make demo-poc` — the confirmation is
required because that step destroys the database volumes. To run the whole automated gate instead (all 16 items in a real
browser): `make demo-e2e`.

Reset the fault mode any time with `make demo-scenario MODE=normal`.

### Demo director controls — สาธิตเหตุการณ์ (P0, landed 2026-08-03)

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

After `make demo-poc`, press
**คืนสู่สภาวะปกติ** then **จำลองแรงดันตก** and demonstrate the whole twin arc on cue.

---

## Topic ๑ — Real-time Data Pipeline (35 pts) · screen: **คุณภาพข้อมูล** (`/pipeline`)

| # | Trigger | Where to look | Expect | Reset |
|---|---|---|---|---|
| 1.1 (5) | (always on) | `/pipeline` → connection pill + throughput KPI | pill **CONNECTED**, msg/s > 0 and rising | — |
| 1.2 (5) | evaluator stopwatch + explicit `docker compose … stop mosquitto`, observe the same DOM drop, then `… start mosquitto`; run `make demo-reconnect` only as separate corroboration | terminal + `/pipeline` connection pill | pill visibly drops, then returns CONNECTED with a higher committed watermark within 30s; corroborating script prints **reconnected AND committed ingest resumed … ≤ 30s** | auto |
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
| 2.3 (10) | press **จำลองอุปกรณ์เสื่อมสภาพ** (§0), then click pump **P-2** | its symbol shape + the SEC card | shape-coded status (not colour alone); **SEC in kWh/m³ with its derivation** (กำลังไฟฟ้า ÷ อัตราการไหล, timestamps, pair skew) + SIMULATED marker — the injection lays a fresh pair so the value is computable on cue, and the card refreshes as the status changes; with no recent scenario the live pair can honestly read "—" | **คืนสู่สภาวะปกติ** |
| 2.4 (10) | trigger a drop (§0), then click the **พื้นที่แรงดันต่ำจำลอง** footprint (or a highlighted pipe) | the affected-customer **drawer** | exactly **200 ราย** (SIMULATED IMPACT, 140 / 35 / 25 mix), 25-row pages (8 pages), a type filter that never changes the 200 headline, and a row's synthetic account / meter / type / scenario address + **12** monthly readings | trigger **normal** — the footprint clears and the drawer closes |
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
> **⚠ Cold-start matters — unless you use the demo director (§0).** The live scoring window
> averages every reading in a clock-hour, so the *backfilled* P-2 reads red only near a true cold
> start. On a warm stack, either run **`make demo-down CONFIRM_VOLUME_RESET=1`** then
> **`make demo-poc`**, or simply
> press **จำลองแรงดันตก** on the twin (§0) — it steers the window deterministically at any stack age.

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
> the footprint and closes the drawer. `PIPE_GIS_ENABLED` (the real Rayong pipe geometry) stays off unless
> the local bundle is built — the footprint itself does not need it. The journey is browser-proven
> on one `/operations` DOM by `e2e/tests/scenario-transitions.spec.ts` (and, on a GIS-enabled stack,
> `topic2-gis.spec.ts`). Provenance and privacy: `docs/data/map-ta-phut-customer-profile.md`.

### Optional GIS view — แผนที่ GIS มาบตาพุด (PR-H, ships DARK)

The `/operations` screen carries a second tab, **แผนที่ GIS มาบตาพุด**, with two explicit
scopes: **Map Ta Phut focus · 19 pipes** loads first, while **Rayong overview · 9,273 pipes**
loads only when selected. Each scope preserves its own center, zoom, bearing, and pitch; switching
back restores that camera, and live incident updates do not recreate the map. The real Rayong pipe
geometry (MapLibre canvas) is synchronized to the same live scenario state, with visible expected,
source-ingested, and rendered counts plus a field-level provenance legend — pipe lines/attributes are **REAL**
(from the delivered shapefile), the `0.54 kWh/m³` figure is an **OFFICIAL** East Water
2025 system-wide reference (context only, never a station value or target), and device
status, the P-2 placement/pipe binding, and customer impact remain **SIMULATED**.
Shapefile proximity is not hydraulic connectivity; the GIS surface does not infer network direction,
endpoint connectivity, or customer-to-pipe relationships.

The map opens on an attributed **Street** basemap and can switch in place to **Satellite**
(Esri World Imagery), **Terrain** (OpenTopoMap), or **Offline** without recreating the
MapLibre canvas or losing either scope camera. The layer panel independently controls
PIPE RY, the Rayong dataset extent, the Map Ta Phut focus extent, selected pipe,
SIMULATED incident/impact overlays, and the SIMULATED P-2 marker. The two extent layers
come from the verified manifest bounds and are explicitly dataset envelopes, not
administrative/service boundaries. Pumps, tanks, valves, and service zones remain
disabled with `No authoritative Rayong dataset`; no Munbon or invented Rayong assets are
substituted. If the active online provider fails, the UI names that failure and switches
to Offline while retaining PIPE RY. Offline contains no packaged contextual tiles.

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

## Detailed criterion playbooks

Use these playbooks when rehearsing, training a second operator, or presenting to evaluators. The
topic tables above remain the fast index; the sections below are the complete operating contract.
Before starting, run `make demo-poc`, keep the candidate checkout unchanged, use a dedicated
browser profile with no personal tabs or credentials, and create an absolute evidence directory
outside the worktree. A true cold reset is never implicit and still requires fresh authorization.

For a formal evidence run, record the operator, observer, candidate SHA, Compose file/project,
browser version, local timezone, start/end timestamps, deviations, and evidence filenames. A green
automated check corroborates a manual demonstration; it does not replace a criterion that explicitly
requires DevTools, IDE, Swagger, or human-visible proof.

### Playbook 1.1 — MQTT connection and continuous committed ingest (5 pts)

**Prerequisites** — `make demo-poc` ends `✓ POC READY`; `/pipeline` is open; the connection
pill is green/`CONNECTED`; the normal simulator is running; no scenario injection is active.

**Operator steps**

1. Read aloud and record the current **แถวที่เขียนลง DB** value and the current time.
2. Keep the same `/pipeline` page open without reloading for up to 30 seconds.
3. Point out that the committed-row value increases while the connection pill remains connected.
4. Optionally open `/api/pipeline/status` in a second tab as corroboration, without replacing the UI.

**Narration** — “The long-running simulator publishes continuous telemetry through the simulated
MQTT broker. This counter is accepted, committed Timescale data—not merely messages received by the
subscriber before validation.”

**Visible proof** — One unchanged `/pipeline` page shows `CONNECTED`, throughput above zero, and a
strictly larger committed-row count than the recorded baseline.

**Pass** — Within 30 seconds, committed rows increase by at least 1 and the connection pill is still
connected at the proof time.

**Fail** — The count is absent, flat for 30 seconds, decreases, or advances only after a reload; the
pill is disconnected/pending; or the operator can show only a raw received-message counter.

**Reset / recovery** — No reset is normally needed. If the stack is unhealthy, stop the scoring
walkthrough, restore `MODE=normal`, rerun preflight, and start 1.1 again with a new baseline.

**Evidence to retain** — Before/after screenshots of the same page, timestamps, baseline/final
committed counts, `/api/pipeline/status` capture, operator/observer names, and candidate SHA.

**Common failure modes** — Confusing received callbacks with committed rows; watching a stale tab;
starting while the simulator is in a fault mode; or claiming success from throughput alone.

**Hostile-judge challenge** — Let the evaluator choose the baseline value and stopwatch start, then
ask the operator to explain why the DB counter proves validated persistence rather than MQTT receipt.

### Playbook 1.2 — Automatic broker reconnect and resumed persistence (5 pts)

**Prerequisites** — Item 1.1 is green; `/pipeline` is already open and connected; committed rows are
rising; a terminal is at the repository root; the operator has permission to restart only Mosquitto.

**Operator steps**

1. Record the connected pill and current committed-row watermark on the open page.
2. Give the evaluator the stopwatch. Start it immediately before pressing Enter on:

   ```bash
   docker compose --file infra/docker-compose.yml --project-name pwa-demo stop mosquitto
   ```

3. Keep watching the same DOM until the pill visibly becomes disconnected or pending.
4. Start the broker again without reloading the page:

   ```bash
   docker compose --file infra/docker-compose.yml --project-name pwa-demo start mosquitto
   ```

5. Stop the evaluator's clock only after the pill is connected **and** committed rows exceed the
   pre-outage watermark. Record the elapsed time; it must be no more than 30.000 seconds.
6. If desired, run `make demo-reconnect` afterward as separate machine-measured corroboration. Its
   fast Compose restart may be shorter than the UI polling interval, so it does not replace the
   primary stop/observe/start browser proof.

**Narration** — “The 30-second budget covers the operator action, broker restart, reconnect,
subscription acknowledgement, and evidence that durable ingest resumed.”

**Visible proof** — The page visibly shows outage then recovery without reload; the evaluator's
stopwatch is at most 30.000 seconds; and the committed counter exceeds the outage watermark. If the
separate script is run, its `reconnected AND committed ingest resumed` line is corroboration only.

**Pass** — Connected **and** committed-row growth are both observed no later than 30,000 ms after the
restart action begins.

**Fail** — No visible outage occurs; only the socket reconnects but committed rows stay flat; the
elapsed time exceeds 30,000 ms; the page reloads; or the broker remains stopped after any error.

**Reset / recovery** — A successful script run returns with the broker available. A nonzero exit does
**not** guarantee recovery: explicitly verify Mosquitto is running and healthy, restart only that
service if needed, run `make demo-poc`, then repeat from a new watermark.

**Evidence to retain** — Full terminal transcript, before/outage/recovered screenshots or continuous
video, committed watermarks, evaluator-measured milliseconds, optional script transcript, Compose
identity, candidate SHA, and timestamps.

**Common failure modes** — Starting the clock after Docker returns; using only the fast restart script
and never seeing an outage; proving reconnect from a status API without showing the page; accepting
`received` growth instead of committed growth; stale polling.

**Hostile-judge challenge** — Give the evaluator the stopwatch and let them call the start before the
command is entered. Require the operator to show both reconnection and a post-outage DB commit.

### Playbook 1.3 — Average endpoint response in literal Chrome DevTools (5 pts)

**Prerequisites** — Use Google Chrome in a dedicated clean profile; the application is visibly
healthy; no personal tabs/bookmarks/profile data are exposed; the candidate is clean merged main;
follow `docs/item-1.3-devtools-evidence.md` and prepare temporary raw-HAR plus final evidence paths.

**Operator steps**

1. Open `/pipeline`, then literal Chrome DevTools → **Network**; enable Preserve log and Disable cache.
2. Filter exactly `/api/telemetry/P-2/latest` and generate at least five requests.
3. Select an evaluator-chosen row and show GET, HTTP 200, Headers, `Server-Timing: db;dur=…`, Response,
   and Timing. The response must include `asset_id`, `ts`, `signal`, `value`, `run_id`, `simulated`.
4. Export HAR with content to a temporary path, capture readable Headers and Timing PNGs, and inspect
   the screenshots pixel-by-pixel. If any `Cookie`, authorization, token, session data, personal
   browser chrome, or unhealthy application error is visible, recapture or redact before attesting.
5. Run `make demo-verify-item13-evidence` with the required metadata, then revalidate its manifest.

**Narration** — “This is browser round-trip timing from the real Chrome Network panel. Playwright,
curl, the application latency table, and `Server-Timing` are corroboration, not a substitute for
literal Chrome DevTools evidence.”

**Visible proof** — At least five filtered request rows; readable Headers and Timing views; an
evaluator-selected request with GET/200; `Server-Timing`; required JSON fields; clean screenshots.

**Pass** — Every selected exact endpoint entry is GET/200 with finite timing, at least five entries
exist, arithmetic browser mean is ≤500 ms, required fields and `Server-Timing` exist, sanitization
passes, and two humans sign the screenshot review with no visible sensitive/personal/error surface.

**Fail** — Fewer than five rows; wrong URL/method/status; any failure or non-finite timing; mean over
500 ms; missing field/header; only automated/curl evidence; visible Cookie/session/personal data;
unhealthy red application state; or a manifest attestation that does not match the pixels.

**Reset / recovery** — Clear the Network log and recapture the entire item. Never hand-edit a
manifest. Keep the raw HAR isolated until sanitized artifacts pass, then remove it only under the
approved evidence-retention procedure.

**Evidence to retain** — Sanitized HAR, manifest, clean Headers/Timing PNGs, SHA256SUMS, Chrome
version, timezone, operator plus independent reviewer identities, timestamps, runtime URL, and SHA.

**Common failure modes** — Treating server DB duration as browser duration; averaging displayed
rounded numbers incorrectly; retaining raw HAR; self-attesting screenshots without visual review;
capturing personal browser chrome or a simultaneous disconnected error.

**Hostile-judge challenge** — Let the evaluator choose any filtered request, recompute the HAR mean,
inspect required response fields, and compare screenshot pixels to the redaction attestation.

### Playbook 1.4 — Timescale write and correct historical retrieval (10 pts)

**Prerequisites** — Normal committed ingest is advancing; TimescaleDB is healthy; `/pipeline` shows
the 15-minute retrieval panel; a second terminal can run `scripts/show-hypertable.sql`.

**Operator steps**

1. Run the Item 1.4 SQL command shown above and retain the entire catalog/range output.
2. Point to the catalog result proving `telemetry` is a Timescale hypertable with at least one chunk.
3. On `/pipeline`, show a non-empty 15-minute P-2 history table.
4. Read the first three timestamps from the UI and show they are in ascending order.
5. Refresh only the data control, if available, and show a newly committed reading enters the range.

**Narration** — “The same validated telemetry is stored in a real Timescale hypertable and retrieved
by a bounded time-range query. The UI orders the returned series oldest-to-newest for plotting.”

**Visible proof** — Catalog identifies the hypertable and chunks; SQL returns rows; UI shows a
non-empty bounded P-2 range with parseable ascending timestamps.

**Pass** — Hypertable catalog proof succeeds, chunk count is positive, the 15-minute query is
non-empty, and all visible timestamps are ordered ascending with no duplicates invented by the UI.

**Fail** — A normal PostgreSQL table is presented as Timescale merely by name; no chunks; empty or
unbounded retrieval; descending/unsorted UI timestamps; or API-only evidence with no rendered rows.

**Reset / recovery** — Read-only demonstration; no reset. If empty, confirm normal ingest and time
window, wait for a current P-2 sample, rerun preflight, and restart the criterion without seeding data.

**Evidence to retain** — SQL transcript, catalog/chunk output, range output, UI screenshot with
timestamps, query time window, candidate SHA, and operator/observer timestamps.

**Common failure modes** — Confusing SQL display order with API order; showing historical seed rows
outside the 15-minute window; using table existence instead of hypertable catalog proof.

**Hostile-judge challenge** — Let the evaluator choose one returned timestamp and reconcile it
between the SQL/API evidence and the rendered row, then ask for the Timescale chunk proof.

### Playbook 1.5 — One invalid Asset ID amid uninterrupted good MQTT traffic (10 pts)

**Prerequisites** — The long-running normal simulator is present and `FAULT_MODE=normal`; `/pipeline`
is open without reload; committed rows are increasing; record DLQ and committed-row baselines.

**Operator steps**

1. Wait for and record at least one new valid committed row immediately before injection.
2. Run `make demo-scenario MODE=bad_asset` exactly once and retain its run/message IDs and PUBACK.
3. On the same page, show DLQ grows by exactly 1 and find `PWA-UNKNOWN-DEVICE-000` with that Run ID.
4. Keep watching until at least three more good rows commit; confirm DLQ remains baseline + 1.

**Narration** — “A short-lived publisher sends one bad MQTT envelope beside the normal simulator.
Validation quarantines it automatically; the main subscriber and durable good-data flow continue.”

**Visible proof** — Terminal says one envelope was PUBACKed and the normal simulator remained
running; the live DLQ row matches Asset ID and Run ID; committed rows rise before and after.

**Pass** — Good traffic is committed before injection; DLQ delta is exactly 1; one matching unknown
Asset ID/Run ID appears without reload; and at least three further valid rows commit afterward.

**Fail** — Continuous all-bad mode; simulator recreation; direct DB insertion; missing PUBACK/IDs;
DLQ delta not exactly 1; valid traffic stalls; row appears only after manual refresh.

**Reset / recovery** — None should be needed because the normal simulator never changes mode. If the
precondition is violated, restore `MODE=normal`, rerun preflight, and establish new counters.

**Evidence to retain** — Before/after KPI screenshots, terminal output, run/message IDs, matching
DLQ row, timestamps, candidate SHA, and a short video proving same-DOM continuity.

**Common failure modes** — Using an old all-bad fault mode; trusting total DLQ rather than delta;
missing valid traffic after the injection; confusing demo-director rows with the MQTT path.

**Hostile-judge challenge** — Ask the operator to prove the simulator container identity did not
change, the bad envelope crossed MQTT, and good commits continued on both sides of the injection.

### Playbook 2.1 — Resolution-independent SVG schematic and zoom (5 pts)

**Prerequisites** — `/operations` is open on the logical schematic; browser zoom is 100%; the twin
is fully rendered; reset view is available.

**Operator steps**

1. Show the full schematic and capture the initial view.
2. Click **ขยายเข้า** at least three times, then **ขยายออก** once; pan if requested.
3. Point out sharp text/lines and unchanged component geometry; optionally inspect the root `<svg>`.
4. Show vector primitives (`path`, `circle`, `rect`, `line`) and no raster `<image>` substitute.
5. Use reset view and show the original framing returns.

**Narration** — “The process twin is rendered as SVG vector components. Zoom changes its `viewBox`,
not a bitmap resolution, so symbols and pipes remain crisp.”

**Visible proof** — Smooth zoom/pan; no pixelation; multiple vector primitives; no raster schematic;
reset restores the full view.

**Pass** — ViewBox/framing changes on zoom, lines and labels remain legible, the schematic contains
vector primitives and no `<image>` fallback, and reset restores the baseline view.

**Fail** — Browser page zoom is mistaken for schematic zoom; raster image is used; clipping or blur
prevents inspection; controls do nothing; reset fails.

**Reset / recovery** — Click the reset-view control and leave the logical schematic selected.

**Evidence to retain** — Before/zoomed/reset screenshots or continuous video, DOM inspector capture
showing the SVG root/primitives, viewport size, browser version, and SHA.

**Common failure modes** — Subjective “looks crisp” claim with no SVG proof; using browser zoom;
optional GIS canvas substituted for the scored logical vector schematic.

**Hostile-judge challenge** — Let the evaluator repeatedly zoom to an arbitrary area and inspect the
DOM to verify the visible pipes/symbols are vector elements, not a raster screenshot.

### Playbook 2.2 — Live device-status update without refresh (5 pts)

**Prerequisites** — `/operations` shows `เชื่อมต่อแล้ว`; P-2 is visible; press **คืนสู่สภาวะปกติ**
and wait for normal; do not reload after establishing the baseline.

**Operator steps**

1. Record the normal P-2 symbol, connection state, active run ID, and time on the loaded page.
2. Press **จำลองแรงดันตก** in the on-screen scenario panel.
3. Keep hands off browser refresh and watch the same P-2 symbol leave normal.
4. Point out the new run ID and the non-colour-only status shape/text.
5. Press **คืนสู่สภาวะปกติ** and watch the same DOM return to normal.

**Narration** — “The open twin receives status changes through its live socket. The demo director
creates traceable `source='DEMO'` rows directly in Timescale; it is deterministic demonstration data,
not MQTT provenance and not production PWA telemetry.”

**Visible proof** — Connection stays live; P-2 changes normal → warning/critical → normal on one
unreloaded page; run ID changes; shape/text as well as colour communicates state.

**Pass** — The same loaded DOM visibly changes after the action, without manual refresh, and returns
to normal on reset; the rendered status agrees with the active scenario/model state.

**Fail** — A page reload is needed; only an API response changes; socket disconnects; static mock
values are shown; colour alone communicates status; reset leaves stale status.

**Reset / recovery** — Apply normal and wait for P-2 normal. If it does not recover within 30 seconds,
stop the walkthrough and treat the criterion as failed rather than reloading around it.

**Evidence to retain** — Continuous video showing address bar and no reload, before/fault/recovery
timestamps, run IDs, connection indicator, candidate SHA, operator/observer names.

**Common failure modes** — Snapshot API/DOM agreement presented as a transition; hidden refresh;
confusing band warning with later model critical; claiming director data traversed MQTT.

**Hostile-judge challenge** — Let the evaluator keep control of the reload key and choose when the
operator applies the scenario; require fault and recovery on the untouched page.

### Playbook 2.3 — Pump anomaly, shape status, and recomputable SEC (10 pts)

**Prerequisites** — `/operations` is connected; P-2 is normal; the scenario card is enabled; no
impact drawer obscures the pump; the operator knows SEC units are kWh/m³.

**Operator steps**

1. Press **จำลองอุปกรณ์เสื่อมสภาพ** and wait for P-2 to become non-normal on the same page.
2. Click P-2 and open the SEC card.
3. Read power kW, flow m³/h, both observation timestamps, pair skew, formula, and SEC result aloud.
4. Recompute `power ÷ flow` with a calculator and compare to the displayed kWh/m³ value.
5. Point to the shape-coded status and every `SIMULATED` marker; then recover to normal.

**Narration** — “SEC is derived from the newest sufficiently aligned power and flow observations.
The `source='DEMO'` scenario rows do not traverse MQTT; they are visibly simulated values used to
exercise the same stored-data SEC and model paths.”

**Visible proof** — Non-normal P-2 with non-colour shape; SEC card names P-2; finite power/flow;
timestamps; pair skew ≤120 seconds; visible quotient; matching recomputation; SIMULATED label.

**Pass** — Flow is positive, values/timestamps are present, skew ≤120 seconds, and displayed SEC
matches power ÷ flow within shown rounding while the selected pump is visibly non-normal.

**Fail** — SEC is `—` during the prepared scenario; missing inputs/timestamps/skew; stale selected
pump; arithmetic mismatch; colour-only status; missing SIMULATED disclosure; false MQTT/real claim.

**Reset / recovery** — Press **คืนสู่สภาวะปกติ** and wait for normal. Close the device card if the
next criterion needs an unobstructed schematic.

**Evidence to retain** — One readable screenshot containing symbol, SEC result, formula, timestamps,
skew, units and SIMULATED label; calculator result; run ID; candidate SHA; timestamps.

**Common failure modes** — Clicking before the scenario fresh pair lands; using stale power/flow;
quoting rounded numbers that cannot recompute; calling direct demo rows real data.

**Hostile-judge challenge** — Let the evaluator perform the division and choose whether to inspect
the API values; require the operator to explain freshness/skew and simulated provenance.

### Playbook 2.4 — Pressure-drop pipe impact and 200-customer journey (10 pts)

**Prerequisites** — Logical schematic selected; P-2 normal; no footprint, affected pipe, or drawer;
`MTP_CUSTOMER_IMPACT_ENABLED=1`; customer data is explicitly synthetic/SIMULATED IMPACT.

**Operator steps**

1. Record the clean no-incident baseline, then press **จำลองแรงดันตก**.
2. As soon as the footprint appears, click **พื้นที่แรงดันต่ำจำลอง** before waiting for model critical.
3. Show highlighted pipe, one drawer, headline **200**, mix 140/35/25, 25 rows, and 8 pages.
4. Navigate to page 8; apply a type filter and prove the 200 headline does not change.
5. Open one customer; show synthetic account/meter/address and exactly 12 monthly readings; verify
   one row's usage equals current reading minus previous reading.
6. Close the drawer and open the same incident through a highlighted pipe (keyboard Enter is valid).
7. Apply normal; prove normal P-2, no footprint, no affected pipe, and no drawer.

**Narration** — “The demo topology joins a pressure incident to a deterministic set of 200 simulated
service accounts. The fault rows carry `source='DEMO'`; the customer-to-pipe binding and impact are
SIMULATED IMPACT, not real customer identities or an operational hydraulic model.”

**Visible proof** — Footprint and highlighted pipe; 200 / 140-35-25; 25×8 pagination; stable headline
under filter; detailed synthetic account with 12 consistent readings; both entry paths; complete reset.

**Pass** — Every listed visible predicate succeeds on one incident, and recovery simultaneously
leaves normal P-2 plus zero footprint, zero affected pipes, and zero drawer.

**Fail** — Waiting for critical lets the footprint disappear before click; wrong count/mix/pages;
filter changes headline; missing detail/readings; only one entry path; stale impact after recovery;
or any claim that the 200 accounts/customer-to-pipe mapping are real.

**Reset / recovery** — Apply normal and wait for the full four-part closure barrier. Do not begin a
new drop until the old footprint, pipe highlighting, drawer, and selection are gone.

**Evidence to retain** — Continuous video from baseline through recovery; screenshots of footprint,
drawer count/mix, final page, filter, detail/readings, pipe entry, recovery; run ID, SHA, timestamps.

**Common failure modes** — Rehearsal ordering race; stale drawer from a prior episode; headline vs
filtered count confusion; optional GIS pipe geometry misrepresented as an operational hydraulic
network or actual account binding.

**Hostile-judge challenge** — Require both footprint and pipe entry, page 8, an evaluator-selected
customer/month arithmetic check, a random filter, and complete recovery with no developer help.

### Playbook 2.5 — Source structure: config and at least three components (5 pts)

**Prerequisites** — Open the clean exact-SHA repository in the IDE; show `git rev-parse HEAD`; keep
`/operations` open in a browser so source can be related to the running surface.

**Operator steps**

1. Open `web/src/features/twin/twin.config.ts` and identify data-driven layout/status configuration.
2. Open `DeviceSymbol.tsx`, `PipeEdge.tsx`, and `ProcessSchematic.tsx` as three distinct components.
3. Trace imports from `ProcessSchematic` and the operations screen to prove the files are wired.
4. Match one visible device and pipe on `/operations` to the corresponding component source.

**Narration** — “The twin is decomposed into configuration, device symbols, pipe edges, and the
composed schematic. These are active runtime modules, not orphan sample files.”

**Visible proof** — Exact SHA in terminal/IDE; one config file; three named component files; import
chain to the active `/operations` screen; matching visible device/pipe.

**Pass** — The evaluator sees configuration plus at least three distinct, imported components and
can trace them to the running twin at the candidate SHA.

**Fail** — Files are untracked, from another SHA, generated snippets, orphaned from runtime, fewer
than three components, or the operator cannot connect them to the visible screen.

**Reset / recovery** — Close source tabs if desired; do not edit or format files during evidence
capture because that would dirty and invalidate the candidate.

**Evidence to retain** — IDE screenshot(s) showing paths and imports, terminal SHA, clean status,
browser screenshot, operator/observer identities, and timestamp.

**Common failure modes** — Counting config as a component; showing tests rather than production
components; using a dirty working tree; proving file existence but not runtime wiring.

**Hostile-judge challenge** — Let the evaluator choose one of the three components and require the
operator to trace its import/call chain to the visible element without code changes.

### Playbook 3.1 — Trained model artifact, algorithm, parameters, and provenance (5 pts)

**Prerequisites** — `/predictive` is loaded; API and model card are healthy; terminal uses the exact
Compose stack for the candidate; no model file is rebuilt during the demonstration.

**Operator steps**

1. Run `docker compose --file infra/docker-compose.yml --project-name pwa-demo exec -T api sha256sum /srv/artifacts/model.pkl`.
2. On the Trained-Model card show Ridge, `alpha`, StandardScaler, health/PTTF metrics, model MAE and
   baseline MAE, artifact filename, and all 64 visible artifact digest characters.
3. Compare all 64 UI characters to `sha256sum`; optionally compare `/api/model.artifact_sha256` too.
4. Explain that artifact SHA and training-data SHA are different provenance objects.

**Narration** — “The running API loaded this serialized `model.pkl`. Its exact bytes match the full
digest shown in the UI; Ridge parameters and evaluation metrics come from the loaded bundle.”

**Visible proof** — Complete matching 64-hex digest in terminal/UI, `model.pkl`, Ridge, parameters,
preprocessing, model metric better than baseline, and visible SIMULATED model-output disclosure.

**Pass** — Container, API, and UI artifact hashes are identical; digest is 64 lowercase hex;
algorithm/parameters/preprocessing are shown; model MAE is lower than baseline MAE.

**Fail** — Only a shortened hash; comparing data hash to artifact hash; stale file outside the
container; missing algorithm/parameters; model metric no better than baseline; digest mismatch.

**Reset / recovery** — Read-only; no reset. A mismatch stops certification—do not copy or edit a
model during the demo. Rebuild and reaccept a new candidate through the full lifecycle.

**Evidence to retain** — Terminal `sha256sum`, full model-card screenshot, `/api/model` response,
container/Compose identity, candidate SHA, timestamps, operator/observer names.

**Common failure modes** — Comparing truncated digest visually; confusing model artifact and
training dataset hashes; showing source estimator code instead of the loaded bytes.

**Hostile-judge challenge** — Let the evaluator choose arbitrary digest segments to compare and ask
why the artifact hash differs from the data hash and why the metric beats its baseline.

### Playbook 3.2 — Health Score and PTTF change across two datasets (5 pts)

**Prerequisites** — `/predictive` shows both healthy and degraded dataset tiles; `/api/model` is
available; model outputs and datasets are visibly marked SIMULATED.

**Operator steps**

1. Show both dataset names, Health Score, PTTF in days, and any visible `≥` lower-bound marker.
2. Read all four visible numbers aloud; capture `/api/model` as corroboration.
3. Confirm healthy minus degraded Health Score is at least 15 points.
4. Confirm healthy PTTF is strictly greater than degraded PTTF in the visible rendered values.

**Narration** — “The same loaded model is evaluated on two simulated input datasets. A healthier
condition produces materially higher health and longer predicted time to failure.”

**Visible proof** — One screen contains both named tiles, distinct visible health/PTTF values,
correct direction, lower-bound notation where censored, and SIMULATED markers.

**Pass** — Visible healthy health − degraded health ≥15, and visible healthy PTTF > degraded PTTF;
each displayed value agrees with `/api/model` after documented formatting.

**Fail** — Values differ only in hidden attributes; rounded visible PTTFs are equal; direction is
reversed; lower-bound PTTF is presented as exact; missing SIMULATED disclosure.

**Reset / recovery** — Read-only; no reset. Reload only before starting if the panel is stale, never
between the two values being compared.

**Evidence to retain** — Single screenshot of both complete tiles, `/api/model` capture, arithmetic
comparison, candidate SHA, browser version, timestamps, operator/observer names.

**Common failure modes** — Quoting stale example numbers from documentation; comparing API values
that are not visibly rendered; hiding censored/lower-bound semantics.

**Hostile-judge challenge** — Let the evaluator read the visible numbers and perform both inequality
checks; require the operator to explain any `≥` marker and simulated dataset provenance.

### Playbook 3.3 — Model-health threshold changes the same twin within 30 seconds (5 pts)

**Prerequisites** — `/operations` is connected and P-2 normal; one page remains loaded; scenario
panel visible; stopwatch/video ready; do not pre-spend the timing budget on setup.

**Operator steps**

1. Give the evaluator the stopwatch and press **จำลองแรงดันตก** or **จำลองอุปกรณ์เสื่อมสภาพ**.
2. Start timing immediately before the button/POST action.
3. On the same loaded twin, point out the early band `warning` when using pressure drop.
4. Continue without refresh until P-2 becomes model-path `critical`; stop the clock.
5. Apply normal and verify the same page returns to normal; record recovery separately.

**Narration** — “The immediate pressure warning is a signal-band event. The later critical state is
the untouched scoring loop broadcasting model health. The `source='DEMO'` inputs are simulated
direct-Timescale rows, while the model-to-twin propagation is the real runtime path.”

**Visible proof** — Same loaded page, no reload; action/run ID; optional warning then critical;
critical timestamp ≤30.000 seconds; shape/text state; recovery on the same DOM.

**Pass** — P-2 reaches model-driven critical no later than 30,000 ms from the operator action on
the same page, and API/model state corroborates the visible result without substituting for it.

**Fail** — Timer starts after action; only band warning is shown; transition at 30,001 ms or later;
page reload; API-only proof; pre-seeded critical state with no observed transition.

**Reset / recovery** — Apply normal and wait up to 30 seconds for the same loaded twin to return to
normal and clear incident visuals. A failed recovery is recorded, not hidden by reload.

**Evidence to retain** — Continuous video including action and timer, run ID, critical/recovery
milliseconds, v2 rehearsal timing archive when formal, candidate SHA, operator/observer signatures.

**Common failure modes** — Conflating warning with model critical; stopwatch starts too late;
presenting a snapshot; false claim that director input traversed MQTT.

**Hostile-judge challenge** — Evaluator controls the stopwatch and refresh key, chooses the fault,
and demands explanation of band-stage warning versus model-stage critical.

### Playbook 3.4 — Swagger feedback API with verified database persistence (5 pts)

**Prerequisites** — Swagger `/docs` and TimescaleDB are healthy; terminal can run a read-only
marker-scoped SQL query. Create the marker once, print it, and use that exact value in Swagger:

```bash
export FEEDBACK_MARKER="judge-$(date +%Y%m%d-%H%M%S)-$$"
echo "$FEEDBACK_MARKER"
docker compose --file infra/docker-compose.yml --project-name pwa-demo \
  exec -T timescaledb psql -U pwa -d pwa \
  -c "SELECT count(*) FROM feedback WHERE note = '$FEEDBACK_MARKER';"
```

The preflight count must be zero. If it is not, generate a new marker before submitting anything.

**Operator steps**

1. Open Swagger `/docs`, expand `POST /api/feedback`, click **Try it out**.
2. Execute `{"asset_id":"P-2","verdict":"confirmed","note":"<FEEDBACK_MARKER>"}`, replacing
   the placeholder with the exact printed marker.
3. Show HTTP 200 and response fields `stored: true`, positive `id`, `asset_id`, `verdict`, `created_at`.
4. Query the database by the exact marker and reconcile exactly one row and the same returned ID:

   ```bash
   docker compose --file infra/docker-compose.yml --project-name pwa-demo \
     exec -T timescaledb psql -U pwa -d pwa \
     -c "SELECT id, asset_id, verdict, note, created_at FROM feedback WHERE note = '$FEEDBACK_MARKER';"
   ```

5. Preserve the row by default. Only on an explicitly preauthorized disposable demo database,
   after evidence is retained, delete the exact marker-owned row and prove zero remain:

   ```bash
   docker compose --file infra/docker-compose.yml --project-name pwa-demo \
     exec -T timescaledb psql -U pwa -d pwa \
     -c "DELETE FROM feedback WHERE note = '$FEEDBACK_MARKER' RETURNING id;"
   docker compose --file infra/docker-compose.yml --project-name pwa-demo \
     exec -T timescaledb psql -U pwa -d pwa \
     -c "SELECT count(*) FROM feedback WHERE note = '$FEEDBACK_MARKER';"
   ```

**Narration** — “Swagger is exercising the documented live endpoint. The returned identity comes
from the database, and this marker-scoped query proves the acknowledgement represents one persisted
row rather than a canned response.”

**Visible proof** — Swagger request/200 response, unique marker, `stored:true`, positive ID, and a
database query returning exactly one row with the same ID. Cleanup is not score proof.

**Pass** — One valid Swagger request returns 200/stored/ID; database contains exactly one matching
marker row with that ID.

**Fail** — Custom application form substituted for Swagger; non-200; missing stored/ID; no DB
verification; duplicate/mismatched row; or any cleanup without environment-owner authorization.

**Reset / recovery** — Leave the evidenced row and record its marker/ID unless the environment owner
has preauthorized cleanup on a disposable database. In that authorized case, delete only
`WHERE note = '<unique-marker>'` and verify zero matches. Never run an unscoped feedback delete.

**Evidence to retain** — Swagger operation/request/response screenshot, marker, returned ID, DB
SELECT transcript, candidate SHA, Compose identity, timestamps and signers. If authorized cleanup
was performed, retain the scoped DELETE and zero-count transcripts too.

**Common failure modes** — Reusing a marker; validating only OpenAPI existence; accepting an ack
without persistence; cleanup error overwriting the original failure.

**Hostile-judge challenge** — Let the evaluator invent the marker/verdict, execute Swagger, and
choose the returned ID that the operator must reconcile with the database.

### Playbook 3.5 — Prioritized worst-health worklist (5 pts)

**Prerequisites** — `/predictive` worklist has at least three rows; `/api/worklist?limit=3` is
available; allow a quiet scoring window so UI/API can be compared without mid-cycle drift.

**Operator steps**

1. Show ranks 1–3, asset IDs, visible Health Scores, and PTTF on the worklist.
2. Open `/api/worklist?limit=3` in a second tab or terminal.
3. Compare each of the first three visible ranks/assets/health values to the response.
4. Show ranks are 1,2,3 and Health Scores are ascending—lowest/worst first.

**Narration** — “This is a computed maintenance priority list: the lowest current health ranks
first. The first three visible rows correspond directly to the live API response.”

**Visible proof** — At least three rendered rows; contiguous ranks; ascending health; literal
rank/asset/health correspondence with the API; visible SIMULATED status.

**Pass** — Three API and UI rows agree in one quiet sample; ranks equal 1..3; health values are
non-decreasing from worst to better; no row is hidden or truncated so comparison is possible.

**Fail** — Static table; descending/broken order; repeated/skipped ranks; fewer than three rows;
only hidden metadata agrees; UI/API mismatch ignored as “live drift.”

**Reset / recovery** — Read-only. If a scoring cycle changes rows during comparison, wait for the
next quiet sample and restart all three comparisons rather than mixing timestamps.

**Evidence to retain** — UI screenshot of first three full rows, matching API response, timestamp,
candidate SHA, operator/observer names, and note of the quiet comparison window.

**Common failure modes** — Assuming rank label proves sorting; comparing only one row; mixing API
and UI samples from different scoring cycles; reading rounded health from the wrong cell.

**Hostile-judge challenge** — Evaluator chooses any of ranks 1–3 and asks for exact API/UI identity,
then asks the operator to explain why lower health means higher priority.

### Playbook 3.6 — Model-local root-cause analysis changes with the induced fault (5 pts)

**Prerequisites** — P-2 normal; `/predictive` worklist and RCA panel healthy; scenario controls
enabled; labels have enough width to show complete Thai/English signal names.

**Operator steps**

1. Apply normal, then **จำลองอุปกรณ์เสื่อมสภาพ**; wait for non-normal P-2.
2. Select P-2 in the worklist and show a ranked RCA whose different TOP cause is
   **การสั่นสะเทือน · Vibration**; record the run ID.
3. Apply normal, then **จำลองลูกปืนร้อนผิดปกติ**; wait for a visible non-normal symptom/status.
4. Re-select P-2 and show the TOP cause changes to **อุณหภูมิลูกปืน · Bearing Temp**; record run ID.
5. Show contributions are ordered by descending absolute magnitude and labels are not clipped.

**Narration** — “These bars are local attribution for P-2's current model window, not one global
feature-importance chart reused for every fault. Changing the induced symptom changes the leading
model cause while retaining ranked contributions.”

**Visible proof** — Two allow-listed scenarios and run IDs; non-normal symptom each time; complete
bilingual labels; Vibration first for vibration anomaly; Bearing Temp first for bearing anomaly;
contributions sorted by absolute magnitude; SIMULATED disclosure.

**Pass** — The two scenarios yield two different TOP rendered causes exactly as named, both with a
visible non-normal device state, ordered bars, and fully readable labels.

**Fail** — Same top cause for both; pressure drop used as the second discriminating scenario;
global/static importance; healthy-looking device with claimed fault; clipped labels; API-only proof.

**Reset / recovery** — Apply **คืนสู่สภาวะปกติ** and wait for P-2 normal. For serialized automated
suite convention only, the harness may restore pressure_drop; a human walkthrough should end normal.

**Evidence to retain** — Two RCA screenshots, both run IDs, status/symptom, visible full labels and
bar order, optional API corroboration, candidate SHA, timestamps, operator/observer identities.

**Common failure modes** — Using stale selected-device RCA; assuming positive contribution only;
choosing two scenarios that share the same worn trajectory; truncated bilingual labels.

**Hostile-judge challenge** — Evaluator chooses the order of the two faults and demands the top cause
change on screen, then asks why global feature importance would not satisfy this criterion.

## Hostile second-operator rehearsal protocol

This protocol tests operability; it is separate from `make demo-rehearsal`, which verifies a scripted
browser route and evidence provenance. Run it only after all source changes are merged and the exact
candidate SHA, runtime, and external evidence directory are frozen.

**Roles and independence**

- The **operator** must not be a developer of the candidate changes. They receive this runbook,
  approved demo credentials, the primary TOR, and the preauthorized recovery scope.
- The **hostile observer** chooses challenge order, controls the stopwatch, records each criterion,
  and may ask any hostile-judge challenge in the playbooks.
- Candidate developers must be absent and unreachable for the scored interval. No private chat,
  terminal control, code change, command suggestion, or recovery advice is allowed.

**Execution**

1. Observer records `git rev-parse HEAD`, `git status --porcelain`, runtime artifact SHA, Compose
   identity, external evidence path, operator/observer names, and start time. Any dirty source or
   SHA/runtime mismatch is a stop condition.
2. Start continuous screen/voice recording. The operator follows the playbooks using only the
   supplied materials; the observer chooses at least one recovery drill and may reorder challenges
   where prerequisite state permits.
3. Execute every criterion 1.1–3.6. For each, the observer records PASS or FAIL, proof filenames,
   measured values, reset result, and any deviation from the written steps. No partial point or
   verbal assurance converts a failed predicate to PASS.
4. Record every request for help and every intervention. A developer intervention, candidate edit,
   unapproved destructive action, skipped criterion, unrecovered state, or missing literal proof
   makes the hostile rehearsal FAIL even if automated gates remain green.
5. Finish normal, rerun source/runtime identity checks, checksum the external evidence, and have both
   participants sign the record. Never rewrite a failure as a pass; retain the failed record and run
   a new rehearsal after remediation.

**Signed external record template**

```text
hostile-rehearsal/v1
candidate_sha:
runtime_artifact_sha256:
compose_file_and_project:
external_evidence_directory:
started_at / finished_at:
operator_name_and_signature:
observer_name_and_signature:
operator_is_not_candidate_developer: yes/no
candidate_developers_absent_and_unreachable: yes/no
developer_interventions: 0
criteria: 1.1=PASS ... 3.6=PASS
recovery_drill_and_result:
deviations_or_help_requests:
recording_filename_and_sha256:
evidence_index_filename_and_sha256:
source_clean_and_same_sha_before_after: yes/no
overall_result: PASS/FAIL
```

**Pass** — Both signers attest all 16 criteria passed at one unchanged SHA, zero developer
interventions occurred, recovery stayed within preauthorized scope, and checksummed literal evidence
supports every row. Anything less is rehearsal evidence to improve, not independent closure.

---

## Automated verification (the gate)

```bash
make demo-e2e     # runs all 16 items in a real browser against the live stack (~1 min)
```
Green corroborates that every scored implementation path is wired and demonstrable under the
automated predicates. It does not replace literal DevTools/IDE/Swagger evidence, an independent
operator rehearsal, or primary-TOR interpretation. Spec ids map 1:1 to the rows above
(`e2e/tests/topic{1,2,3}-*.spec.ts`); the demo-director transition arc of §0 is verified by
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
EVIDENCE_DIR=/absolute/path/outside/worktree \
  PIPE_GIS_ENABLED=1 \
  PIPE_GIS_APPROVED_SOURCE_FINGERPRINT=<approved-source-sha256> \
  PIPE_GIS_APPROVED_BUNDLE_SHA256=<approved-bundle-sha256> \
  CONFIRM_GIS_EVIDENCE_RETENTION=1 \
  make demo-gis-acceptance
# Separate destructive authorization only:
EVIDENCE_DIR=/absolute/path/outside/worktree make demo-e2e-cold CONFIRM_VOLUME_RESET=1
```

`demo-gis-acceptance` is the warm, GIS-enabled browser gate. It proves wheel zoom, drag pan,
configured zoom bounds, fit/reset, twenty repeated zoom/pan cycles, 1280×720 and 1920×1080
resizes, the attributed Street source with provider requests intercepted inside Playwright,
focus-first loading, the 19/9,273 source-loaded GeoJSON payload-row counts, non-blank
rendering, independent focus
and overview cameras, and the complete P-2 drop → highlighted pipe → dashed low-pressure area →
200 affected customers → recovery journey while zoomed and panned. The same Canvas element and
camera must survive live updates. Console, page, and WebGL errors revoke acceptance.

The resulting `demo-gis-acceptance/v2` JSON retains raw timing samples, the presentation-machine
browser/hardware metadata, the agreed 2,000/100/50 ms budgets, trusted source snapshots, runtime
source/bundle approvals, and SHA-256 records for an always-on Playwright trace and video. Evidence
uses the browser's native host identity rather than an operating-system-emulating device preset;
the evaluator fails closed when either operating system is unrecognized or the user agent
contradicts `navigator.platform`.
Evidence must be written outside the clean exact-`origin/main` worktree.
`CONFIRM_GIS_EVIDENCE_RETENTION=1`
acknowledges that those recordings will be retained; review the external artifacts under the
organization’s evidence-handling policy before sharing them. This warm gate never resets volumes.
Input-to-next-paint is measured conservatively from the captured wheel/pointer input until a task
scheduled from the next animation frame, which runs after that frame’s paint opportunity; raw
samples remain in the archive so reviewers can audit the p95 calculation. A sibling `SHA256SUMS`
file binds the finalized v2 JSON, trace, video, and supporting files.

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
