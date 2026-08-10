#!/usr/bin/env bash
# Gate A2 judge rehearsal (Phase-4 exit-gate item). Runs the readiness gate, then drives the
# literal judge sequence against the LIVE stack (docs/demo-runbook.md item 2.4 + the ≤30 s
# item-3.3 budget) and archives four measured timings — trigger→area, click→drawer,
# model-critical, and recovery — into a demo-rehearsal/v2 JSON stamped with HEAD, source
# cleanliness, and the model artifact hash. A breach leaves a result:failed archive AND exits
# non-zero; the verdict is reported from the archive itself. Certification fails closed before
# preflight unless the canonical remote is current, HEAD equals origin/main, the candidate is clean,
# and evidence resolves outside the candidate. It verifies those source invariants again afterward.
#
# Usage: scripts/demo-rehearsal.sh   (or: make demo-rehearsal)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
TRUSTED_GIT=/usr/bin/git
EXPECTED_ORIGIN_HTTPS="https://github.com/SubhajL/pwa-bigdata-demo.git"
EXPECTED_ORIGIN_SSH="git@github.com:SubhajL/pwa-bigdata-demo.git"

die() { echo "REFUSED: $*" >&2; exit 2; }

[ -x "$TRUSTED_GIT" ] || die "trusted Git executable is unavailable: $TRUSTED_GIT"

# Repository-selection environment variables override `-C`. Keep candidate inspection tied to
# the worktree that owns this script, exactly as the acceptance harness does.
candidate_git() {
  env -i PATH=/usr/bin:/bin "$TRUSTED_GIT" -C "$ROOT" "$@"
}

[ -n "${EVIDENCE_DIR:-}" ] \
  || die "EVIDENCE_DIR is required and must be an absolute directory outside the worktree"
case "$EVIDENCE_DIR" in
  /*) ;;
  *) die "EVIDENCE_DIR must be absolute: $EVIDENCE_DIR" ;;
esac
EVIDENCE_DIR=$(python3 - "$EVIDENCE_DIR" <<'PY'
import os
import sys
print(os.path.realpath(sys.argv[1]))
PY
)
case "$EVIDENCE_DIR/" in
  "$ROOT/"*) die "EVIDENCE_DIR must resolve outside the worktree: $EVIDENCE_DIR" ;;
esac

origin_url=$(candidate_git remote get-url origin 2>/dev/null || echo "")
case "$origin_url" in
  "$EXPECTED_ORIGIN_HTTPS"|"$EXPECTED_ORIGIN_SSH") ;;
  *) die "rehearsal requires the canonical GitHub origin; got '${origin_url:-<missing>}'" ;;
esac

# Refresh remote truth immediately before any rehearsal activity. A stale tracking ref must never
# certify a detached or branch candidate that no longer equals canonical main.
candidate_git fetch --quiet origin main \
  || die "cannot refresh origin/main; rehearsal requires current remote truth"
sha=$(candidate_git rev-parse HEAD 2>/dev/null) || die "cannot resolve HEAD"
origin_main=$(candidate_git rev-parse refs/remotes/origin/main 2>/dev/null) \
  || die "cannot resolve origin/main"
[ "$sha" = "$origin_main" ] \
  || die "rehearsal requires HEAD == origin/main ($sha != $origin_main)"
status_before=$(candidate_git status --porcelain --untracked-files=normal 2>/dev/null) \
  || die "cannot inspect worktree status"
[ -z "$status_before" ] || die "rehearsal requires a clean worktree before preflight"
branch=$(candidate_git rev-parse --abbrev-ref HEAD 2>/dev/null) || die "cannot resolve branch"

# 1. Stamp the evidence path with HEAD + a UTC timestamp + PID, mirroring the acceptance manifest.
#    The same sha is passed to the spec so the filename and the in-file sha cannot diverge.
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
REHEARSAL_OUT="${REHEARSAL_OUT:-${EVIDENCE_DIR%/}/rehearsal-${stamp}-${sha:0:12}-$$.json}"
case "$REHEARSAL_OUT" in
  /*) ;;
  *) die "REHEARSAL_OUT must be absolute when set: $REHEARSAL_OUT" ;;
esac
REHEARSAL_OUT=$(python3 - "$REHEARSAL_OUT" <<'PY'
import os
import sys
print(os.path.realpath(sys.argv[1]))
PY
)
[ "$(dirname "$REHEARSAL_OUT")" = "$EVIDENCE_DIR" ] \
  || die "REHEARSAL_OUT must be a direct child of EVIDENCE_DIR: $EVIDENCE_DIR"
mkdir -p "$(dirname "$REHEARSAL_OUT")"
if [ -e "$REHEARSAL_OUT" ]; then
  echo "REFUSED: REHEARSAL_OUT already exists (refusing to clobber evidence): $REHEARSAL_OUT" >&2
  exit 2
fi
export REHEARSAL_OUT REHEARSAL_SHA="$sha"

# Bind the rehearsal to literal item-1.3 Chrome evidence captured for this exact candidate. The
# verifier independently refreshes origin/main, checks clean source, and revalidates every hash.
[ -n "${ITEM13_EVIDENCE_MANIFEST:-}" ] \
  || die "ITEM13_EVIDENCE_MANIFEST is required before rehearsal"
case "$ITEM13_EVIDENCE_MANIFEST" in
  /*) ;;
  *) die "ITEM13_EVIDENCE_MANIFEST must be absolute: $ITEM13_EVIDENCE_MANIFEST" ;;
esac
ITEM13_EVIDENCE_MANIFEST=$(python3 - "$ITEM13_EVIDENCE_MANIFEST" <<'PY'
import os
import sys
print(os.path.realpath(sys.argv[1]))
PY
)
[ "$(dirname "$ITEM13_EVIDENCE_MANIFEST")" = "$EVIDENCE_DIR" ] \
  || die "ITEM13_EVIDENCE_MANIFEST must be a direct child of EVIDENCE_DIR: $EVIDENCE_DIR"
[ -f "$ITEM13_EVIDENCE_MANIFEST" ] \
  || die "ITEM13_EVIDENCE_MANIFEST is not a regular file: $ITEM13_EVIDENCE_MANIFEST"
ITEM13_RUNTIME_URL="${ITEM13_RUNTIME_URL:-http://localhost:5173}"
python3 "$ROOT/scripts/verify-item13-evidence.py" verify \
  --manifest "$ITEM13_EVIDENCE_MANIFEST" \
  --evidence-dir "$EVIDENCE_DIR" \
  --sha "$sha" \
  --runtime-url "$ITEM13_RUNTIME_URL" \
  >/dev/null \
  || die "item-1.3 evidence failed exact-SHA revalidation"
item13_manifest_name=$(basename "$ITEM13_EVIDENCE_MANIFEST")
item13_manifest_sha256=$(python3 - "$ITEM13_EVIDENCE_MANIFEST" <<'PY'
import hashlib
import pathlib
import sys
print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())
PY
)

# 2. Readiness gate (preserves volumes; brings the stack up and proves every scored surface live).
"$ROOT/scripts/demo-preflight.sh"

# 3. Drive + measure. Capture the Playwright exit code WITHOUT aborting, so the verdict is always
#    reported from the archive (a breach writes result:failed before it fails the gate).
echo "→ rehearsing the judge sequence (archive → $REHEARSAL_OUT) …"
rehearse_rc=0
( cd "$ROOT/e2e" && pnpm exec playwright test --config playwright.rehearsal.config.ts ) || rehearse_rc=$?

# Re-read remote and worktree state before interpreting the archive. This catches source mutation,
# a remote advance, or an origin rewrite that occurred while the browser sequence was running.
after_origin_url=$(candidate_git remote get-url origin 2>/dev/null || echo "")
remote_after_failure=""
if [ "$after_origin_url" != "$origin_url" ]; then
  remote_after_failure="origin URL changed during rehearsal"
elif ! candidate_git fetch --quiet origin main; then
  remote_after_failure="cannot refresh origin/main after rehearsal"
fi
after_sha=$(candidate_git rev-parse HEAD 2>/dev/null || echo "")
after_origin_main=$(candidate_git rev-parse refs/remotes/origin/main 2>/dev/null || echo "")
after_branch=$(candidate_git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "")
status_after=$(candidate_git status --porcelain --untracked-files=normal 2>/dev/null \
  || echo "source status unavailable")
source_failure="$remote_after_failure"
[ "$after_sha" = "$sha" ] \
  || source_failure="${source_failure:+$source_failure; }HEAD changed during rehearsal"
[ "$after_origin_main" = "$origin_main" ] \
  || source_failure="${source_failure:+$source_failure; }origin/main changed during rehearsal"
[ -z "$status_after" ] \
  || source_failure="${source_failure:+$source_failure; }worktree became dirty during rehearsal"

# Promote the browser-produced v1 timing record into a wrapper-verified v2 archive. The trusted
# source snapshots are written into the artifact itself, so later reviewers do not need terminal
# output to know whether the candidate remained clean and equal to canonical main.
if [ -f "$REHEARSAL_OUT" ]; then
  python3 - "$REHEARSAL_OUT" "$sha" "$origin_main" "$branch" "$origin_url" \
    "$after_sha" "$after_origin_main" "$after_branch" "$after_origin_url" \
    "$status_after" "$source_failure" "$remote_after_failure" "$TRUSTED_GIT" \
    "$item13_manifest_name" "$item13_manifest_sha256" "$ITEM13_RUNTIME_URL" <<'PY'
import json
import sys

(
    _, path, sha, origin_main, branch, origin_url, after_sha, after_origin_main,
    after_branch, after_origin_url, status_after, source_failure, remote_after_failure,
    trusted_git, item13_manifest_name, item13_manifest_sha256, item13_runtime_url,
) = sys.argv
with open(path, encoding="utf-8") as handle:
    archive = json.load(handle)
archive["schema"] = "demo-rehearsal/v2"
archive["source_before"] = {
    "sha": sha,
    "origin_main": origin_main,
    "branch": branch,
    "origin_url": origin_url,
    "clean": True,
}
archive["source_after"] = {
    "sha": after_sha,
    "origin_main": after_origin_main,
    "branch": after_branch,
    "origin_url": after_origin_url,
    "clean": not bool(status_after),
}
archive["source_tool"] = {
    "git_command_resolved": trusted_git,
    "remote_verified_before": True,
    "remote_verified_after": not bool(source_failure),
}
archive["item13_evidence"] = {
    "manifest_filename": item13_manifest_name,
    "manifest_sha256": item13_manifest_sha256,
    "runtime_url": item13_runtime_url,
}
if source_failure:
    archive["result"] = "invalid"
    archive["failure_reason"] = source_failure
with open(path, "w", encoding="utf-8") as handle:
    json.dump(archive, handle, indent=2, sort_keys=True)
    handle.write("\n")
PY
fi

# 4. Report the archived verdict (python3 is a hard project dependency, per demo-preflight.sh). The
#    reporter carries its OWN teeth: exit 1 on a timing breach OR a dirty worktree (uncertifiable
#    evidence), independent of the Playwright exit code.
verdict_rc=0
if [ -f "$REHEARSAL_OUT" ]; then
  python3 - "$REHEARSAL_OUT" <<'PY' || verdict_rc=$?
import json, sys
a = json.load(open(sys.argv[1]))
t, thr = a["timings"], a["thresholds"]
before, after = a["source_before"], a["source_after"]
passed = a["result"] == "passed"
clean = bool(before["clean"]) and bool(after["clean"])
on_main = all(
    value == a["sha"]
    for value in (before["sha"], before["origin_main"], after["sha"], after["origin_main"])
)
print("────────────────────────────────────────")
print(f"  trigger → footprint   {t['trigger_to_area_ms']:>7} ms  (≤ {thr['trigger_to_area_ms']})")
print(f"  click → drawer(200)   {t['click_to_drawer_ms']:>7} ms  (≤ {thr['click_to_drawer_ms']})")
print(f"  model → critical      {t['model_critical_ms']:>7} ms  (≤ {thr['model_critical_ms']})")
print(f"  recovery (cleared)    {t['recovery_ms']:>7} ms  (≤ {thr['recovery_ms']})")
print(f"  sha {a['sha'][:12]} · clean={clean} · branch={before['branch']} · artifact {a['artifact_sha256'][:12]}…")
print(f"  captured {a['captured_at_utc']}")
print("────────────────────────────────────────")
if not passed:
    if a["result"] == "invalid":
        print("✗ NOT CERTIFIABLE — " + a.get("failure_reason", "source verification failed"))
    else:
        print("✗ REHEARSAL FAILED — " + "; ".join(a["breaches"]))
    sys.exit(1)
if not clean:
    print("✗ NOT CERTIFIABLE — dirty worktree; timings are within budget but this is not valid Gate A2 evidence")
    sys.exit(1)
if not on_main:
    print("✗ NOT CERTIFIABLE — archived SHA differs from origin/main")
    sys.exit(1)
print("✓ REHEARSED — every judge-sequence timing within budget, clean worktree at origin/main")
sys.exit(0)
PY
else
  echo "✗ REHEARSAL FAILED — no archive was produced (see the Playwright output above)"
  verdict_rc=1
fi

if [ -n "$source_failure" ]; then
  echo "✗ NOT CERTIFIABLE — $source_failure" >&2
  verdict_rc=1
fi

# The run fails if EITHER the Playwright process failed OR the archived verdict is not certifiable.
if [ -n "$source_failure" ]; then
  exit 2
fi
if [ "$rehearse_rc" -ne 0 ] || [ "$verdict_rc" -ne 0 ]; then
  exit 1
fi
