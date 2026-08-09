# Coding Log — fix latent GIS/twin selector ambiguity (PIPE_GIS=1)

**Date:** 2026-08-09 · **Branch:** `fix/gis-proof-selector` · **Parent:** `383859a` (main)
**Lifecycle:** g-coding (surfaced by the Path-4 PIPE_GIS=1 acceptance)

## What & why

Activating REAL GIS (`PIPE_GIS_ENABLED=1`) ran the six previously-dark `topic2-gis.spec.ts` proofs
for the first time SINCE PR-J made `MTP_CUSTOMER_IMPACT_ENABLED=1` the demo default. Proof 2.2/2.4
failed with a Playwright **strict-mode violation**: `page.getByText("ผู้ใช้น้ำที่ได้รับผลกระทบ")`
(substring) resolved to **2 elements** — the `ImpactPanel` CardTitle (`ImpactPanel.tsx:34`, exactly
the phrase) AND PR-J's drawer button (`ImpactPanel.tsx:59`, "ดูรายชื่อผู้ใช้น้ำที่ได้รับผลกระทบ",
which *contains* the phrase, gated behind the enriched-impact breakdown). The proofs were never
re-run at PIPE_GIS=1 after PR-J added the button, so the ambiguity stayed latent. **The feature
works** — 5/6 GIS proofs + all 31 core specs passed; only this locator was ambiguous.

## Fix (2 files, test-only)

`{ exact: true }` so the assertion matches ONLY the CardTitle, preserving the intent ("the
affected-customer panel stays visibly next to the real geometry") without the substring collision:
- `e2e/tests/topic2-gis.spec.ts:346` (the failing GIS proof).
- `e2e/tests/topic2-twin.spec.ts:74` — the SAME latent bug in the logical-twin proof, flagged by
  Codex (QCHECK R1); it had been passing at PIPE_GIS=0 on timing luck (the drawer button renders
  only when the breakdown is loaded), a real flake risk. No product code touched.

## Verify

- `tsc --noEmit` clean. `rg 'getByText("ผู้ใช้น้ำที่ได้รับผลกระทบ")'` → no bare-substring match
  remains anywhere under `e2e/tests/`.
- Ran each fixed spec against the live PIPE_GIS=1 stack: topic2-gis 2.2/2.4 → 1 passed (5.8s);
  topic2-twin 2.4 → 1 passed (4.9s).
- QCHECK 2-tier: R1 Opus DRY (topic2-gis) + Codex found topic2-twin → fixed. R2 Opus (substitute
  for a quota-killed Codex) DRY on the full 2-file diff — confirmed the other phrase occurrences are
  aria-labels (invisible to `getByText`) or the drawer `<h2>` ("phrase · SIMULATED IMPACT", not
  exact, drawer-closed), so no residual ambiguity.

## Post-merge

Re-ran the full `PIPE_GIS_ENABLED=1` `demo-acceptance-3x` at the merged SHA `b8cad1b`:
**✓ ACCEPTED — 3 consecutive runs (exit 0 @ 119/122/121s), 37 passed each** (31 core + all six
real-geometry GIS proofs, was 31 pass/6 skip at `PIPE_GIS_ENABLED=0`). Manifest
`demo-acceptance/v2`, `dirty:false`, artifact `43abe804…`, bundle hash `566a6b1d…`. Archived at
`/tmp/pwa-gis1-evidence/acceptance-20260809T003530Z-b8cad1beacf5-warm-66126.json`. Demo restored to
normal baseline afterward.

## Codex Tier-2 confirmation (post-merge)

The standing Tier-2 reviewer is **Codex `gpt-5.6-sol`**; during the QCHECK above it was terminated
mid-run twice (transient environment kills, not findings), so Opus stood in per the substitution
ladder. On operator request the actual **Codex Tier-2** was re-run post-merge over the exact PR-#50
range (`git diff 383859a..b8cad1b`) and returned **NO FINDINGS ABOVE LOW — round is DRY**, agreeing
with the Opus substitute:

- `{ exact: true }` is correct — the `ImpactPanel` CardTitle (`ImpactPanel.tsx:34`) is exactly the
  phrase; the longer drawer trigger (`:59`) is a legitimate tested element; the GIS view
  intentionally renders `ImpactPanel` beside the map (`OperationsTwinScreen.tsx:636`). **No product
  defect masked.**
- Assertion intent preserved in both specs; no other shared-label `getByText` substring ambiguity
  under `e2e/tests/`; the `SIMULATED IMPACT` checks stay drawer-scoped. No false-pass/false-fail;
  exact-match correctly excludes the button and the `AffectedCustomerDrawer` heading. Test-only scope.
