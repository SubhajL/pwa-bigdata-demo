# Coding Log — Pipe RY contextual GIS

## Context

- Created: 2026-08-10 21:11:05 +07
- Branch: `feat/pipe-ry-contextual-gis`
- Baseline: `972c3c298fbdf616452bb0f5eaa392fd7955d4e6` (`origin/main`)
- Goal: replace the intentionally blank PIPE RY canvas with a credible, provenance-explicit contextual GIS while preserving the verified real-versus-simulated boundary and fail-closed PIPE GIS activation.
- Workspace protection: the dirty primary checkout at `/Users/subhajlimanond/dev/pwa-bigdata-demo` was not modified; implementation is isolated in `/Users/subhajlimanond/dev/worktrees/pwa-pipe-ry-contextual-gis.20260810`.
- Semantic-search limitation: Auggie was available only through an interface without a real two-second deadline, so the required fallback was used. Directly inspected `CLAUDE.md`, `POC_SPEC.md`, `docs/data/pipe-ry-provenance.md`, `docs/demo-runbook.md`, `web/src/features/twin/GisNetworkView.tsx`, `gis.config.ts`, `gisAdapter.ts`, `GisScopeSwitcher.tsx`, `GisPipeDetails.tsx`, `OperationsTwinScreen.tsx`, their Vitest suites, both GIS Playwright suites, and `smart-cms-app@2119988` via `git show`.

## Plan Draft A — client-native contextual GIS catalog

### Overview

Keep the verified backend bundle contract unchanged and enrich the existing MapLibre client. Add a typed basemap and operational-layer catalog, visible attribution/provenance, manifest-derived extent overlays, a selected-pipe layer, and honest unavailable entries for missing Rayong asset datasets.

### Files to Change

- `web/src/features/twin/gisLayers.ts` — typed basemap/layer catalog, raster style sources, extent GeoJSON, visibility helpers.
- `web/src/features/twin/GisLayerControls.tsx` — category and individual visibility controls, basemap selector, availability and attribution UI.
- `web/src/features/twin/GisNetworkView.tsx` — compose basemap/context/pipe/selection/incident layers; distinguish optional tile failure from fatal operational-map failure.
- `web/src/features/twin/gis.config.ts` — stable source/layer IDs and token-driven paint configuration.
- `web/src/screens/OperationsTwinScreen.tsx` — wire selected PIPE RY identity into the map overlay.
- Co-located Vitest files — contract, control behavior, MapLibre wiring, selection, error fallback, attribution.
- `e2e/tests/topic2-gis.spec.ts` and `e2e/gis-acceptance/topic2-gis-interaction.spec.ts` — replace the historical no-external-host assertion with an allowlisted/stubbed basemap contract and prove selector/layer/provenance UX.
- `docs/data/pipe-ry-provenance.md`, `docs/demo-runbook.md` — document network/provider boundaries, derived extents, offline fallback, unavailable authoritative layers.

### Implementation Steps and Functions

1. Add tests for catalog identity, provider attribution, unavailable layers, category/individual toggles, derived extent geometry, selected-pipe styling, online tile failure fallback, and unexpected map failure.
2. Run focused Vitest and confirm RED because the catalog/control/selection contracts do not exist and the old style has no raster sources.
3. Implement the smallest typed catalog and controls.
   - `createBasemapStyle()` builds one MapLibre style containing offline background plus hidden/selected raster layers.
   - `scopeExtentGeoJson()` derives labelled dataset extents from manifest bounds and never labels them administrative boundaries.
   - `GisLayerControls()` renders basemap, category, layer availability, and current-source attribution.
   - `setOperationalLayerVisibility()` maps stable catalog IDs to MapLibre layout visibility.
   - `isBasemapError()` classifies selected external-source failures so PIPE RY remains usable and the UI falls back offline.
4. Add PIPE RY casing/base, selected-pipe, incident highlight, simulated zone, and derived extent layers in explicit z-order; keep one Map instance and existing camera retention.
5. Refactor only as needed to keep functions focused, then run format/lint/typecheck/tests/build/chunk verification.

### Test Coverage

- `lists every supported basemap with complete attribution` — no unattributed external raster source.
- `marks missing Rayong operational datasets unavailable` — never fabricates pumps tanks valves zones.
- `toggles available layers by category and individually` — catalog drives controls using stable IDs.
- `derives extents only from verified manifest bounds` — context is provenance-bound not administrative.
- `adds contextual raster layers beneath operational GIS` — deterministic MapLibre z-order and source wiring.
- `falls back offline on selected basemap tile failure` — contextual outage never kills real PIPE RY.
- `keeps unexpected operational map errors fatal` — blank or corrupt core rendering cannot pass.
- `highlights the selected pipe independently` — click selection has a map-visible overlay.
- `retains incident and camera behavior across controls` — context controls do not recreate map.
- `allows only declared tile providers in browser` — no private source or surprise network host.

### Decision Completeness

- Goal: deliver a credible contextual PIPE RY GIS with street, satellite, terrain, and offline basemaps; layer catalog/control; derived Rayong/focus extents; real pipe, selected pipe, and simulated incident overlays; explicit unavailable status for absent authoritative layers.
- Non-goals: no Munbon data/code copy, no fabricated administrative boundaries or Rayong assets, no offline tile download/prefetch/cache, no GIS backend/schema change, no change to PIPE GIS activation permission/digests, no claim that proximity proves hydraulic connectivity.
- Success criteria: all four basemap choices are reachable and visibly attributed; available operational layers toggle without remount/camera loss; selected pipe is visible; missing asset types are disabled and named unavailable; external tile failure yields an explicit offline fallback while PIPE RY remains ready; fatal core errors still fail closed; unit/E2E/full frontend gates pass three times where prescribed.
- Public interfaces: no API, DB, CLI, migration, or new environment variable. Browser network gains only the declared OSM, Esri World Imagery, and OpenTopoMap raster hosts while GIS is enabled and that basemap is selected.
- Failure modes: selected external tile errors fail open to an explicit offline basemap; unknown/fatal MapLibre, PIPE RY source, layer, or WebGL errors fail closed; malformed manifest extents omit that derived layer; unavailable authoritative layers stay disabled; offline mode never makes external tile requests.
- Rollout/backout: remains behind existing `PIPE_GIS_ENABLED`; rollback is one PR revert and returns to the current blank offline style without backend/data migration. Watch browser tile errors, fallback state, GIS readiness, and existing acceptance performance metrics.
- Acceptance: focused Vitest RED/GREEN; `pnpm --dir web test`, `pnpm --dir web lint`, `pnpm --dir web typecheck`, `pnpm --dir web build`; affected scope three consecutive runs; GIS Playwright with provider routes stubbed; literal runtime browser inspection with attribution, controls, context, selection, and offline fallback.

### Dependencies

- Existing `maplibre-gl@6.1.0`; no new package.
- Online providers are best-effort and must retain their current attribution/terms. Offline mode is the only guaranteed no-network basemap.
- Existing verified PIPE RY manifest/network endpoints and permission gate.

### Wiring Verification

| Component | Entry Point | Registration Location | Schema / Contract |
|---|---|---|---|
| `GisLayerControls` | `GisNetworkView()` map overlay | direct import in `GisNetworkView.tsx` | typed client catalog; no DB |
| Basemap style/catalog | `new maplibregl.Map({style})` | import from `gisLayers.ts` | MapLibre v8 raster source/layer specs |
| Extent overlays | Map `load` source/layer setup | `GisNetworkView` load handler | `GisManifest.datasets.*.bounds_wgs84` |
| Selected-pipe overlay | `gisPipe` screen state | prop from `GisViewSection` to `GisNetworkView` | PIPE RY `properties.pipe_id` |
| Visibility changes | control callbacks | MapLibre `setLayoutProperty` | stable catalog ID to layer-ID registry |
| Basemap fallback | MapLibre `error` event | source-ID classification in map handler | declared raster source IDs only |
| Browser network gate | GIS Playwright page routes | topic 2 / GIS acceptance suites | exact provider host allowlist |

Cross-language schema verification: not applicable; no schema, migration, backend model, or API contract changes.

## Plan Draft B — API-served catalog plus packaged offline tiles

### Overview

Add backend endpoints for a dynamic Rayong layer catalog and serve a licensed, prebuilt offline tile archive or vector-tile package from the local stack. The client would discover all layer metadata and attribution from the API rather than a compiled catalog.

### Files to Change

- Draft A frontend surfaces plus `api/app/routes/twin.py`, `api/app/models.py`, `api/app/gis.py`, API tests, tile-build tooling, curated bundle manifest, Compose/nginx/static-serving configuration, and operator documentation.

### Implementation Steps and Functions

1. Specify failing API/OpenAPI tests for catalog and tile metadata.
2. Confirm RED, then add `GET /api/twin/gis/catalog` and local tile routes.
3. Extend the approved GIS bundle manifest with tile provenance, license, checksums, zooms, and bounds.
4. Wire the frontend dynamically and validate offline rendering.
5. Run backend/frontend/browser/security/size/performance gates.

### Test Coverage

- `catalog rejects unapproved tile provenance` — fail closed on unlicensed bundle.
- `offline tiles stay inside approved bounds` — no foreign or missing archive members.
- `client renders API catalog without fallbacks` — dynamic identity and availability preserved.
- `cold disconnected browser retains context` — packaged tiles prove actual offline geography.

### Decision Completeness

- Goal: authoritative dynamic catalog and truly contextual disconnected operation.
- Non-goals: still no fabricated operational assets or Munbon data.
- Success criteria: disconnected browser displays approved contextual tiles and all catalog provenance.
- Public interfaces: new catalog/tile APIs and expanded manifest schema; requires a migration-compatible versioned bundle.
- Failure modes: invalid/missing licensing or checksums fails closed; unavailable package leaves logical view and PIPE-only view reachable.
- Rollout/backout: new manifest version and data package must be approved before activation; backout removes endpoints and package.
- Acceptance: adds API/OpenAPI, archive integrity, cold browser, storage and latency gates.

### Dependencies

- A redistribution-licensed Rayong tile/vector source, approval record, build pipeline, and material repository/deployment storage not currently available.

### Wiring Verification

| Component | Entry Point | Registration Location | Schema / Contract |
|---|---|---|---|
| Catalog API | `GET /api/twin/gis/catalog` | FastAPI twin router | new versioned catalog schema |
| Offline tiles | browser tile requests | API/static router | approved tile archive manifest |
| Client catalog | GIS screen load | `OperationsTwinScreen` fetch lifecycle | generated TS/OpenAPI contract |

Cross-language verification would be mandatory across Python models/OpenAPI/TypeScript, but cannot be completed until a licensed package is selected.

## Comparative Analysis

- Draft A delivers the requested contextual experience now, preserves the already hardened PIPE RY backend contract, adds no package/storage burden, and degrades honestly when external context is unavailable. Its limitation is that offline mode retains only verified operational geometry plus derived extents, not a full contextual road/terrain tile set.
- Draft B provides genuine disconnected context and a fully dynamic catalog, but it cannot be decision-complete today because no redistribution-approved Rayong tile bundle, license record, build pipeline, or size budget exists. Assuming one would repeat the original authority mistake.
- Both retain real/simulated labels and unavailable operational layers. Draft A has the narrower trust surface and a reversible rollout; Draft B has stronger long-term offline capability after a separately authorized data acquisition phase.

## Unified Execution Plan

### Overview

Execute Draft A now, structured so a future approved offline provider can be added as another catalog entry without rewriting controls or operational layers. Preserve the current API and provenance gates, and explicitly label offline as a no-context fallback rather than pretending it is terrain.

### Files to Change

Use the Draft A file list. Add no backend, database, dependency, or generated GIS dataset files.

### TDD Execution Sequence

1. Write focused catalog/control/map tests and lock assertions.
2. Run them and confirm RED for missing catalog, controls, selection layer, and error classification.
3. Implement catalog/style/extents and presentational controls.
4. Integrate layers and selected-pipe wiring into the one retained map instance.
5. Update browser contracts and docs; refactor only with GREEN tests.
6. Run full gates, affected tests three times, wiring trace, literal browser QA, independent QCHECK, formal `g-check`, remediation, PR, required checks, merge, local-main landing, and exact-SHA post-merge verification.

### Locked Functions and Behavior

- `createBasemapStyle(defaultBasemap)` — declares OSM street, Esri World Imagery, OpenTopoMap terrain, and local offline background with explicit source bounds and attributions.
- `scopeExtentGeoJson(manifest)` — returns at most two derived extent polygons labelled `dataset-extent`, never administrative boundaries.
- `GisLayerControls(props)` — category/individual toggles, four exclusive basemap choices, unavailable reason text, visible current attribution.
- `setLayerVisibility(map, catalogId, visible)` — updates only registered layer IDs and never removes sources or recreates the map.
- `handleMapError(event)` — selected basemap source error switches to offline with a visible degraded notice; every other map error revokes readiness and shows the existing fatal state.
- Selection effect — updates the selected layer filter from `selectedPipeId`; clicking still preserves highlighted-pipe incident precedence.

### Unified Test Coverage

Use all Draft A tests. Browser automation must intercept declared tile URLs before navigation so CI does not scrape community providers; it must prove correct URLs, attribution, selector state, offline no-request behavior, catalog unavailable rows, and operational overlays. Literal interactive QA may use live provider tiles once to verify presentation.

### Unified Decision Completeness

- Goal, non-goals, public interfaces, failure modes, rollout, and acceptance are exactly Draft A.
- Future true-offline contextual tiles are a separate authority/data lifecycle, not silently included here.
- No open implementation decision remains.

### Unified Wiring Verification

Use the Draft A wiring table. Every new component has a production import/call site, every external source has a control/attribution/fallback path, and selected-pipe state traces from `OperationsTwinScreen` through `GisViewSection` to the MapLibre filter.

### Decision-Complete Checklist

- [x] No open decision remains for this implementation.
- [x] All changed public/network surfaces are listed.
- [x] Every behavior change has a named failing test.
- [x] Validation commands are concrete and scoped.
- [x] Wiring table covers every new component and runtime source.
- [x] Rollout, backout, error classification, and authority boundaries are explicit.

## Work Unit (2026-08-10 21:17:19 +07) — Catalog and controls RED

- Goal: lock the client catalog, provenance, availability, category/individual visibility, and manifest-derived extent contract before implementation.
- Tests added: `gisLayers.test.ts` and `GisLayerControls.test.tsx`.
- Initial command: `pnpm test -- --run src/features/twin/gisLayers.test.ts src/features/twin/GisLayerControls.test.tsx`.
- Initial result: rejected as RED because the isolated worktree had no `node_modules` (`vitest: command not found`). Installed exactly the lockfile with `pnpm install --frozen-lockfile`; no dependency or lockfile changed.
- Accepted RED command: `pnpm test -- --run src/features/twin/gisLayers.test.ts src/features/twin/GisLayerControls.test.tsx`.
- Accepted RED result: two suites failed at import resolution because `gisLayers.ts` and `GisLayerControls.tsx` do not exist. This is the expected missing-contract failure; no setup or unrelated failure remained.
- Locked edge behavior: malformed extents are omitted; missing authoritative layers remain disabled; category changes skip unavailable rows; offline has no tile URL; online sources require visible attribution.
- Delegation: one bounded sequential GREEN slice assigned to `terra_implementer`; production allowlist is only `gisLayers.ts` and `GisLayerControls.tsx`. Primary will inspect all edits and independently rerun GREEN.

## Work Unit (2026-08-10 21:35:29 +07) — Contextual map integration and GREEN

- Implemented four explicit basemap modes: OpenStreetMap street, Esri World Imagery satellite, OpenTopoMap terrain, and an honest offline/no-context background.
- Added a controlled layer catalog with category and individual visibility, visible active-provider attribution, PIPE RY provenance/fingerprint, and disabled unavailable pumps, tanks, valves, and service zones.
- Added manifest-derived Rayong and Map Ta Phut dataset-envelope layers. These are explicitly not administrative or service boundaries.
- Added independent selected-pipe rendering, retained incident highlighting, and kept all REAL, DERIVED, and SIMULATED provenance boundaries visible.
- Integrated basemap switching and operational visibility without recreating the MapLibre instance, preserving camera and lazy scope-cache behavior.
- Classified active basemap tile errors as recoverable: the map falls back to offline context while retaining verified PIPE geometry. Core or unknown map errors retain the existing fail-closed behavior.
- Browser tests intercept only the three declared provider hosts and fulfill synthetic pixels, so automated acceptance validates requests and attribution without consuming public tile services.
- Updated provenance and demo documentation with provider attribution, offline limitations, derived-extent limits, and unavailable-layer truth.

### TDD and wiring evidence

- Terra bounded GREEN: catalog/control suites 10/10; primary inspected both allowlisted files and independently reproduced 10/10.
- Integration RED: eight focused behavioral failures for missing style sources, layer/control wiring, selected-pipe filtering, and basemap fallback.
- Integration GREEN: focused scope 63/63 across catalog, controls, `GisNetworkView`, and `OperationsTwinScreen`.
- Wiring: `OperationsTwinScreen` passes selected pipe identity into `GisNetworkView`; `GisNetworkView` consumes the catalog, style factory, extent adapter, and controls; browser specs consume the provider interception helper.
- No backend/API/schema/environment/dependency change was introduced. Existing `PIPE_GIS_ENABLED`, manifest verification, and fail-closed data gate remain authoritative.

### Validation snapshot

- Focused affected scope: 63/63 PASS, then repeated three consecutive times at 63/63 each.
- Full frontend tests: 82 files / 727 tests PASS.
- Frontend lint: PASS.
- Frontend typecheck: PASS.
- Frontend production build: PASS; GIS stayed dynamic-only.
- GIS build-contract tests: 3/3 PASS.
- E2E TypeScript no-emit check: PASS.
- Live repository Playwright GIS suite against the verified local API bundle: 10/10 PASS.
- Browser skill bootstrap found no in-app browser instance (`agent.browsers.list()` was empty), so no claim of literal in-app visual QA is made; repository Playwright evidence is kept distinct.
- `git diff --check`: PASS.

### Provider and authority decisions

- Online providers are context only and do not inherit PIPE RY authority.
- Offline mode deliberately contains no contextual tile pack because no redistribution-approved Rayong package, license record, size budget, or build pipeline exists.
- A truly contextual offline package remains a separately authorized data-acquisition lifecycle; no placeholder geography was fabricated.
- Automated browser runs never request undeclared tile hosts or private source paths.

## QCHECK Remediation (2026-08-10 21:38:56 +07)

Independent read-only QCHECK reported two Medium findings and both were accepted:

1. OSM/OpenTopoMap attribution labels omitted the copyright marker, and attribution could scroll out of view with the layer panel.
2. Layer provenance existed in the catalog but was not rendered per operational-layer row.

Tests were added first and confirmed RED with three expected failures: the exact attribution label mismatch, missing persistent attribution element, and missing provenance in checkbox accessible names. Remediation added exact copyright-bearing attribution, a persistent attribution overlay outside the scroll container, and visible REAL / DERIVED / SIMULATED / UNAVAILABLE tags on every catalog row. The scoped remediation suite is GREEN at 48/48.

## Review (2026-08-10 21:41:00 +07) — working-tree

### Scope

- Reviewed the complete staged 16-file change against `origin/main`.
- Traced catalog/style/control imports into `GisNetworkView`, selected-pipe state from `OperationsTwinScreen`, provider request interception into both browser suites, and documentation against the runtime authority boundary.
- Considered correctness, source/error classification, hidden/inactive provider behavior, accessibility, provider attribution, data provenance, test isolation, and dynamic chunk wiring.

### Findings

No findings after QCHECK remediation.

### Gate evidence

- Focused final suite: 65/65 PASS on three consecutive runs.
- Full frontend suite: 82 files / 729 tests PASS.
- Lint and typecheck: PASS.
- Production build and dynamic-only GIS chunk contract: PASS.
- E2E TypeScript: PASS.
- Live verified-bundle GIS Playwright suite: 10/10 PASS after remediation.
- Staged diff check: PASS.

### Residual risks

- Street, satellite, and terrain availability and current provider terms remain external dependencies; failure is visible and fails open only to honest offline context while PIPE RY remains verified.
- Offline mode has no contextual tile package. Adding one requires a separate licensed-data and evidence lifecycle.
- The in-app Browser was unavailable in this session, so no literal in-app visual claim is included; repository Playwright rendering and interaction evidence remains the verified browser gate.

Disposition: PASS for commit and PR lifecycle.
