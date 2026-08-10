# Item 1.3 literal Chrome DevTools evidence

Item 1.3 is not complete until an operator captures the real Google Chrome DevTools Network
surface. Playwright, `curl`, the in-app response-time table, and an ordinary application
screenshot remain useful corroboration, but they are not substitutes for the requested literal
Headers and Timing views.

## Capture contract

Perform this only from the clean detached worktree at the already merged `origin/main` SHA, after
the runtime has been rebuilt from that worktree and its Compose labels have been inspected.

1. Create one absolute evidence directory outside the detached worktree. Put two PNG screenshots
   directly in it: one readable **Headers** view and one readable **Timing** view. Each must be at
   least 1280×720. Review both images for cookies, authorization values, tokens, and session data;
   redact before verification if any are visible.
2. In Google Chrome DevTools → Network, preserve the log, filter to
   `/api/telemetry/P-2/latest`, and generate at least five requests from `/pipeline`.
3. Export a **HAR with content** to a temporary location outside the final evidence directory. The
   raw HAR is sensitive working material: do not commit or retain it with the certified bundle.
4. Run the sanitizer/verifier below. `CAPTURED_AT` must carry the observed UTC offset and
   `CAPTURE_TIMEZONE` must be the matching IANA timezone.

```bash
export EVIDENCE_DIR=/absolute/external/gate-a2
export CANDIDATE_SHA="$(git rev-parse HEAD)"

make demo-verify-item13-evidence \
  ITEM13_HAR=/absolute/temporary/raw-with-content.har \
  ITEM13_HEADERS_SCREENSHOT="$EVIDENCE_DIR/devtools-headers.png" \
  ITEM13_TIMING_SCREENSHOT="$EVIDENCE_DIR/devtools-timing.png" \
  CHROME_VERSION=140.0.0.0 \
  CAPTURED_AT=2026-08-10T10:00:00+07:00 \
  CAPTURE_TIMEZONE=Asia/Bangkok \
  CANDIDATE_SHA="$CANDIDATE_SHA" \
  RUNTIME_URL=http://localhost:5173
```

The command selects every exact matching URL, refuses fewer than five entries, and requires GET,
HTTP 200, finite browser round-trip time with arithmetic mean ≤500 ms, `Server-Timing: db;dur=…`,
and response content containing `asset_id`, `ts`, `signal`, `value`, `run_id`, and `simulated`.
It reconstructs a minimal HAR containing only those fields, removes cookies/authorization/session
material, and calculates SHA-256 after sanitization. The resulting
`item-1.3-devtools/v1` manifest records Chrome/version, timestamp/timezone, candidate SHA, runtime
URL, filenames, dimensions, sample timings, and hashes.

Revalidate the finalized files at any time:

```bash
python3 scripts/verify-item13-evidence.py verify \
  --manifest "$EVIDENCE_DIR/item13-...-manifest.json" \
  --evidence-dir "$EVIDENCE_DIR" \
  --sha "$CANDIDATE_SHA" \
  --runtime-url http://localhost:5173
```

The utility verifies image structure and dimensions, but a human must still confirm that the
screenshots visibly show Chrome DevTools Headers and Timing. Delete the temporary raw HAR only
after the sanitized HAR and manifest pass revalidation.

## Exact-SHA closure order

Evidence captured before a source PR is merged cannot certify the merge commit. Gate A2 therefore
uses this order:

1. Implement rehearsal hardening and the item-1.3 verifier on an isolated branch.
2. Run tests, independent QCHECK, and formal `g-check` on that branch.
3. Create and admin-merge the PR.
4. Fast-forward local `main` to the merged commit.
5. Create or reuse a clean detached worktree at that merged SHA.
6. Rebuild the runtime from the detached worktree and inspect Compose container labels to confirm
   the candidate Compose file/project.
7. Capture and verify the literal Chrome DevTools HAR and screenshots into the external directory.
8. Run `EVIDENCE_DIR="$EVIDENCE_DIR" make demo-acceptance-3x` and then
   `EVIDENCE_DIR="$EVIDENCE_DIR" ITEM13_EVIDENCE_MANIFEST="$EVIDENCE_DIR/item13-...-manifest.json" make demo-rehearsal`
   from the same detached worktree. Rehearsal revalidates and hash-binds that manifest before
   preflight.
9. Revalidate item-1.3 and reconcile every manifest, archive, filename, SHA-256, source snapshot,
   runtime URL, and Compose identity to the one merged SHA.

The cold-reset target is not part of this sequence. Do not run it without fresh, explicit
`CONFIRM_VOLUME_RESET=1` authorization.
