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

Re-run the full `PIPE_GIS_ENABLED=1` `demo-acceptance-3x` → expect 37 pass ×3 → ACCEPTED (the
PIPE_GIS=1 Gate A2 evidence at the new SHA + bundle hash `566a6b1d…`).
