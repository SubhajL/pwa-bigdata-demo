#!/usr/bin/env bash
# Warm, GIS-enabled browser acceptance. Produces an external exact-SHA archive plus Playwright
# trace/video evidence. This is deliberately separate from cold Gate A1 and literal DevTools 1.3.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd -P)"
TRUSTED_GIT=/usr/bin/git
TRUSTED_NODE=/opt/homebrew/bin/node
TRUSTED_PYTHON=/usr/bin/python3
PLAYWRIGHT_CLI="$ROOT/e2e/node_modules/@playwright/test/cli.js"
EXPECTED_ORIGIN_HTTPS="https://github.com/SubhajL/pwa-bigdata-demo.git"
EXPECTED_ORIGIN_SSH="git@github.com:SubhajL/pwa-bigdata-demo.git"

die() { echo "REFUSED: $*" >&2; exit 2; }
candidate_git() { env -i PATH=/usr/bin:/bin "$TRUSTED_GIT" -C "$ROOT" "$@"; }
realpath_of() {
  "$TRUSTED_PYTHON" - "$1" <<'PY'
import os, sys
print(os.path.realpath(sys.argv[1]))
PY
}

[ -x "$TRUSTED_GIT" ] || die "trusted Git executable is unavailable: $TRUSTED_GIT"
[ -x "$TRUSTED_PYTHON" ] || die "trusted Python executable is unavailable: $TRUSTED_PYTHON"
python_sha256=$("$TRUSTED_PYTHON" - "$TRUSTED_PYTHON" <<'PY'
import hashlib, pathlib, sys
print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())
PY
)
case "${GIS_ACCEPTANCE_TEST_MODE:-0}" in
  0) test_mode=0 ;;
  1) test_mode=1 ;;
  *) die "GIS_ACCEPTANCE_TEST_MODE must be exactly 0 or 1" ;;
esac
[ "${PIPE_GIS_ENABLED:-0}" = "1" ] || die "PIPE_GIS_ENABLED=1 is required"
[ "${CONFIRM_GIS_EVIDENCE_RETENTION:-0}" = "1" ] \
  || die "CONFIRM_GIS_EVIDENCE_RETENTION=1 is required for trace/video capture"
[[ "${PIPE_GIS_APPROVED_SOURCE_FINGERPRINT:-}" =~ ^[0-9a-f]{64}$ ]] \
  || die "PIPE_GIS_APPROVED_SOURCE_FINGERPRINT must be 64 lowercase hex"
[[ "${PIPE_GIS_APPROVED_BUNDLE_SHA256:-}" =~ ^[0-9a-f]{64}$ ]] \
  || die "PIPE_GIS_APPROVED_BUNDLE_SHA256 must be 64 lowercase hex"

[ -n "${EVIDENCE_DIR:-}" ] || die "EVIDENCE_DIR is required and must be absolute outside the worktree"
case "$EVIDENCE_DIR" in /*) ;; *) die "EVIDENCE_DIR must be absolute: $EVIDENCE_DIR" ;; esac
EVIDENCE_DIR=$(realpath_of "$EVIDENCE_DIR")
case "$EVIDENCE_DIR/" in "$ROOT/"*) die "EVIDENCE_DIR must resolve outside the worktree: $EVIDENCE_DIR" ;; esac

origin_url=$(candidate_git remote get-url origin 2>/dev/null || echo "")
case "$origin_url" in
  "$EXPECTED_ORIGIN_HTTPS"|"$EXPECTED_ORIGIN_SSH") ;;
  *) die "GIS acceptance requires the canonical GitHub origin; got '${origin_url:-<missing>}'" ;;
esac
candidate_git fetch --quiet origin main || die "cannot refresh origin/main"
sha=$(candidate_git rev-parse HEAD 2>/dev/null) || die "cannot resolve HEAD"
origin_main=$(candidate_git rev-parse refs/remotes/origin/main 2>/dev/null) || die "cannot resolve origin/main"
[ "$sha" = "$origin_main" ] || die "GIS acceptance requires HEAD == origin/main"
status_before=$(candidate_git status --porcelain --untracked-files=normal) || die "cannot inspect worktree"
[ -z "$status_before" ] || die "GIS acceptance requires a clean worktree before preflight"
branch=$(candidate_git rev-parse --abbrev-ref HEAD)

stamp="$(date -u +%Y%m%dT%H%M%SZ)-${sha:0:12}-$$"
GIS_ACCEPTANCE_OUT="${GIS_ACCEPTANCE_OUT:-${EVIDENCE_DIR%/}/gis-acceptance-${stamp}.json}"
GIS_ACCEPTANCE_ARTIFACT_DIR="${GIS_ACCEPTANCE_ARTIFACT_DIR:-${EVIDENCE_DIR%/}/gis-acceptance-${stamp}-artifacts}"
GIS_ACCEPTANCE_CHECKSUMS="${EVIDENCE_DIR%/}/gis-acceptance-${stamp}-SHA256SUMS"
for candidate in "$GIS_ACCEPTANCE_OUT" "$GIS_ACCEPTANCE_ARTIFACT_DIR"; do
  case "$candidate" in /*) ;; *) die "evidence targets must be absolute: $candidate" ;; esac
done
GIS_ACCEPTANCE_OUT=$(realpath_of "$GIS_ACCEPTANCE_OUT")
GIS_ACCEPTANCE_ARTIFACT_DIR=$(realpath_of "$GIS_ACCEPTANCE_ARTIFACT_DIR")
[ "$(dirname "$GIS_ACCEPTANCE_OUT")" = "$EVIDENCE_DIR" ] \
  || die "GIS_ACCEPTANCE_OUT must be a direct child of EVIDENCE_DIR"
[ "$(dirname "$GIS_ACCEPTANCE_ARTIFACT_DIR")" = "$EVIDENCE_DIR" ] \
  || die "GIS_ACCEPTANCE_ARTIFACT_DIR must be a direct child of EVIDENCE_DIR"
[ ! -e "$GIS_ACCEPTANCE_OUT" ] || die "GIS_ACCEPTANCE_OUT already exists"
[ ! -e "$GIS_ACCEPTANCE_ARTIFACT_DIR" ] || die "GIS_ACCEPTANCE_ARTIFACT_DIR already exists"
[ ! -e "$GIS_ACCEPTANCE_CHECKSUMS" ] || die "GIS_ACCEPTANCE_CHECKSUMS already exists"
mkdir -p "$EVIDENCE_DIR" "$GIS_ACCEPTANCE_ARTIFACT_DIR"

GIS_MANIFEST_URL="${GIS_MANIFEST_URL:-${API_BASE:-http://localhost:8000}/api/twin/gis/manifest}"
if [ "$test_mode" != "1" ]; then
  [ "${API_BASE:-http://localhost:8000}" = "http://localhost:8000" ] \
    || die "production GIS acceptance requires API_BASE=http://localhost:8000"
  [ "${WEB_BASE:-http://localhost:5173}" = "http://localhost:5173" ] \
    || die "production GIS acceptance requires WEB_BASE=http://localhost:5173"
  [ "${COMPOSE_FILE_PATH:-$ROOT/infra/docker-compose.yml}" = "$ROOT/infra/docker-compose.yml" ] \
    || die "production GIS acceptance requires the candidate Compose file"
  [ "${COMPOSE_PROJECT_NAME:-pwa-demo}" = "pwa-demo" ] \
    || die "production GIS acceptance requires COMPOSE_PROJECT_NAME=pwa-demo"
  [ "$GIS_MANIFEST_URL" = "http://localhost:8000/api/twin/gis/manifest" ] \
    || die "production GIS acceptance requires the canonical local GIS manifest"
fi
case "$GIS_MANIFEST_URL" in
  http://*|https://*) ;;
  file://*) [ "$test_mode" = "1" ] || die "file manifest URLs are test-only" ;;
  *) die "GIS_MANIFEST_URL must use http(s)" ;;
esac
manifest_values=$("$TRUSTED_PYTHON" - "$GIS_MANIFEST_URL" <<'PY'
import json, sys, urllib.request
with urllib.request.urlopen(sys.argv[1], timeout=15) as response:
    manifest = json.load(response)
print("\t".join((
    manifest["source"]["fingerprint_sha256"],
    str(manifest["datasets"]["map-ta-phut"]["feature_count"]),
    str(manifest["datasets"]["full"]["feature_count"]),
)))
PY
) || die "cannot validate the live GIS manifest"
IFS=$'\t' read -r runtime_fingerprint focus_count full_count <<< "$manifest_values"
[ "$runtime_fingerprint" = "$PIPE_GIS_APPROVED_SOURCE_FINGERPRINT" ] \
  || die "runtime GIS source fingerprint does not match approval"
[ "$focus_count" = "19" ] || die "runtime Map Ta Phut count is $focus_count, expected 19"
[ "$full_count" = "9273" ] || die "runtime Rayong count is $full_count, expected 9273"

export GIS_ACCEPTANCE_OUT GIS_ACCEPTANCE_ARTIFACT_DIR GIS_ACCEPTANCE_SHA="$sha"
export GIS_APPROVED_BUNDLE_SHA256="$PIPE_GIS_APPROVED_BUNDLE_SHA256"

if [ "$test_mode" = "1" ]; then
  playwright_launcher=$(command -v pnpm 2>/dev/null || echo "")
  [ -n "$playwright_launcher" ] || die "test-mode pnpm stub is unavailable"
  playwright_cli_sha256="test-mode"
else
  [ -x "$TRUSTED_NODE" ] || die "trusted Node executable is unavailable: $TRUSTED_NODE"
  [ -f "$PLAYWRIGHT_CLI" ] || die "project-locked Playwright CLI is unavailable: $PLAYWRIGHT_CLI"
  playwright_launcher="$TRUSTED_NODE"
  playwright_cli_sha256=$("$TRUSTED_PYTHON" - "$PLAYWRIGHT_CLI" <<'PY'
import hashlib, pathlib, sys
print(hashlib.sha256(pathlib.Path(sys.argv[1]).read_bytes()).hexdigest())
PY
)
fi

"$ROOT/scripts/demo-preflight.sh"
echo "→ GIS interaction acceptance (archive → $GIS_ACCEPTANCE_OUT) …"
browser_rc=0
if [ "$test_mode" = "1" ]; then
  ( cd "$ROOT/e2e" && "$playwright_launcher" exec playwright test \
      --config playwright.gis-acceptance.config.ts \
      gis-acceptance/topic2-gis-interaction.spec.ts ) || browser_rc=$?
else
  ( cd "$ROOT/e2e" && "$TRUSTED_NODE" "$PLAYWRIGHT_CLI" test \
      --config playwright.gis-acceptance.config.ts \
      gis-acceptance/topic2-gis-interaction.spec.ts ) || browser_rc=$?
fi

after_origin_url=$(candidate_git remote get-url origin 2>/dev/null || echo "")
remote_failure=""
if [ "$after_origin_url" != "$origin_url" ]; then
  remote_failure="origin URL changed during acceptance"
elif ! candidate_git fetch --quiet origin main; then
  remote_failure="cannot refresh origin/main after acceptance"
fi
after_sha=$(candidate_git rev-parse HEAD 2>/dev/null || echo "")
after_origin_main=$(candidate_git rev-parse refs/remotes/origin/main 2>/dev/null || echo "")
after_branch=$(candidate_git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "")
status_after=$(candidate_git status --porcelain --untracked-files=normal 2>/dev/null || echo "status unavailable")
source_failure="$remote_failure"
[ "$after_sha" = "$sha" ] || source_failure="${source_failure:+$source_failure; }HEAD changed during acceptance"
[ "$after_origin_main" = "$origin_main" ] || source_failure="${source_failure:+$source_failure; }origin/main changed during acceptance"
[ -z "$status_after" ] || source_failure="${source_failure:+$source_failure; }worktree became dirty during acceptance"

# Preserve a structured invalid record even when Playwright or an early browser fixture failed
# before the spec could write its v1 archive. Trace/video (when any) are still hashed below.
if [ ! -f "$GIS_ACCEPTANCE_OUT" ]; then
  "$TRUSTED_PYTHON" - "$GIS_ACCEPTANCE_OUT" "$sha" "$runtime_fingerprint" \
    "$PIPE_GIS_APPROVED_BUNDLE_SHA256" <<'PY'
import json, sys
_, path, sha, source_fp, bundle_fp = sys.argv
archive = {
    "schema": "demo-gis-acceptance/v1", "sha": sha,
    "captured_at_utc": "unavailable", "source_fingerprint_sha256": source_fp,
    "approved_bundle_sha256": bundle_fp,
    "metrics": {"warm_first_useful_render_ms": 9999999, "max_interaction_long_task_ms": 9999999, "p95_input_to_next_paint_ms": 9999999},
    "counts": {"focus_expected": 0, "focus_payload_rows": 0, "focus_rendered": 0, "full_expected": 0, "full_payload_rows": 0, "full_rendered": 0},
    "checks": {}, "cycle_count": 0,
    "samples": {"interaction_long_task_ms": [], "input_to_next_paint_ms": []},
    "runtime_errors": ["browser archive was not produced"],
    "environment": {"user_agent": "unavailable", "platform": "unavailable", "hardware_concurrency": 0, "device_memory_gb": None, "viewport_targets": []},
    "budgets": {"warm_first_useful_render_ms": 2000, "max_interaction_long_task_ms": 100, "p95_input_to_next_paint_ms": 50},
    "breaches": ["browser archive was not produced"], "result": "failed",
}
with open(path, "x", encoding="utf-8") as handle:
    json.dump(archive, handle)
PY
fi

if [ -f "$GIS_ACCEPTANCE_OUT" ]; then
  "$TRUSTED_PYTHON" - "$GIS_ACCEPTANCE_OUT" "$GIS_ACCEPTANCE_ARTIFACT_DIR" \
    "$sha" "$origin_main" "$branch" "$origin_url" \
    "$after_sha" "$after_origin_main" "$after_branch" "$after_origin_url" \
    "$status_after" "$source_failure" "$TRUSTED_GIT" "$browser_rc" \
    "$runtime_fingerprint" "$PIPE_GIS_APPROVED_BUNDLE_SHA256" "$GIS_MANIFEST_URL" \
    "$test_mode" "$playwright_launcher" "$PLAYWRIGHT_CLI" "$playwright_cli_sha256" \
    "$TRUSTED_PYTHON" "$python_sha256" <<'PY'
import hashlib, json, pathlib, sys
(
    _, archive_name, artifact_name, sha, origin_main, branch, origin_url,
    after_sha, after_origin_main, after_branch, after_origin_url, status_after,
    source_failure, trusted_git, browser_rc, runtime_fp, bundle_fp, manifest_url, test_mode,
    playwright_launcher, playwright_cli, playwright_cli_sha256, python_launcher, python_sha256,
) = sys.argv
archive_path, artifact_dir = pathlib.Path(archive_name), pathlib.Path(artifact_name)
with archive_path.open(encoding="utf-8") as handle:
    archive = json.load(handle)
failures = []
if archive.get("schema") != "demo-gis-acceptance/v1": failures.append("browser archive schema invalid")
if archive.get("sha") != sha: failures.append("browser archive SHA mismatch")
if archive.get("source_fingerprint_sha256") != runtime_fp: failures.append("browser source fingerprint mismatch")
if archive.get("approved_bundle_sha256") != bundle_fp: failures.append("browser bundle digest mismatch")
if archive.get("result") != "passed":
    detail = "; ".join(str(value) for value in archive.get("breaches", []))
    failures.append("browser acceptance did not pass" + (f": {detail}" if detail else ""))
if int(browser_rc): failures.append(f"Playwright exited {browser_rc}")
artifacts = []
for path in sorted(artifact_dir.rglob("*")):
    if not path.is_file(): continue
    suffix = path.suffix.lower()
    kind = "trace" if path.name == "trace.zip" else "video" if suffix == ".webm" else "support"
    data = path.read_bytes()
    artifacts.append({
        "path": path.relative_to(artifact_dir).as_posix(), "kind": kind,
        "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest(),
    })
if not any(item["kind"] == "trace" for item in artifacts): failures.append("trace.zip missing")
if not any(item["kind"] == "video" for item in artifacts): failures.append("video.webm missing")
if source_failure: failures.append(source_failure)
archive["schema"] = "demo-gis-acceptance/v2-test" if test_mode == "1" else "demo-gis-acceptance/v2"
archive["test_mode"] = test_mode == "1"
archive["source_before"] = {"sha": sha, "origin_main": origin_main, "branch": branch, "origin_url": origin_url, "clean": True}
archive["source_after"] = {"sha": after_sha, "origin_main": after_origin_main, "branch": after_branch, "origin_url": after_origin_url, "clean": not bool(status_after)}
archive["source_tool"] = {"git_command_resolved": trusted_git, "remote_verified_before": True, "remote_verified_after": not bool(source_failure)}
archive["browser_tool"] = {"launcher_resolved": playwright_launcher, "playwright_cli": playwright_cli, "playwright_cli_sha256": playwright_cli_sha256}
archive["evidence_tool"] = {"python_command_resolved": python_launcher, "python_sha256": python_sha256}
archive["runtime_activation"] = {"manifest_url": manifest_url, "source_fingerprint_sha256": runtime_fp, "approved_bundle_sha256": bundle_fp, "evidence_retention_confirmed": True}
archive["artifacts"] = artifacts
if failures:
    archive["result"] = "invalid"
    archive["failure_reason"] = "; ".join(failures)
with archive_path.open("w", encoding="utf-8") as handle:
    json.dump(archive, handle, indent=2, sort_keys=True)
    handle.write("\n")
PY
fi

# Bind the finalized v2 archive and every captured artifact from outside the mutable JSON index.
"$TRUSTED_PYTHON" - "$GIS_ACCEPTANCE_OUT" "$GIS_ACCEPTANCE_ARTIFACT_DIR" "$GIS_ACCEPTANCE_CHECKSUMS" <<'PY'
import hashlib, json, pathlib, sys
_, archive_name, artifact_name, checksum_name = sys.argv
archive_path, artifact_dir, checksum_path = map(pathlib.Path, (archive_name, artifact_name, checksum_name))
archive = json.loads(archive_path.read_text(encoding="utf-8"))
targets = [(archive_path, archive_path.name)]
for item in archive.get("artifacts", []):
    path = artifact_dir / item["path"]
    targets.append((path, f"{artifact_dir.name}/{item['path']}"))
with checksum_path.open("x", encoding="utf-8") as handle:
    for path, relative in targets:
        handle.write(f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {relative}\n")
PY

verdict_rc=0
if [ -f "$GIS_ACCEPTANCE_OUT" ]; then
  "$TRUSTED_PYTHON" - "$GIS_ACCEPTANCE_OUT" <<'PY' || verdict_rc=$?
import json, sys
with open(sys.argv[1], encoding="utf-8") as handle: archive = json.load(handle)
passed = archive.get("result") == "passed"
print("────────────────────────────────────────")
print(f"  warm useful render       {archive['metrics']['warm_first_useful_render_ms']:>7} ms  (≤ {archive['budgets']['warm_first_useful_render_ms']})")
print(f"  max interaction longtask {archive['metrics']['max_interaction_long_task_ms']:>7} ms  (≤ {archive['budgets']['max_interaction_long_task_ms']})")
print(f"  p95 input → next paint   {archive['metrics']['p95_input_to_next_paint_ms']:>7} ms  (≤ {archive['budgets']['p95_input_to_next_paint_ms']})")
print(f"  focus/full payload rows  {archive['counts']['focus_payload_rows']} / {archive['counts']['full_payload_rows']}")
print(f"  trace/video artifacts    {sum(a['kind'] in ('trace', 'video') for a in archive['artifacts'])}")
print(f"  sha {archive['sha'][:12]} · clean={archive['source_after']['clean']}")
print("  checksums external SHA256SUMS written")
print("────────────────────────────────────────")
if not passed:
    print("✗ GIS ACCEPTANCE NOT CERTIFIABLE — " + archive.get("failure_reason", "; ".join(archive.get("breaches", []))))
    raise SystemExit(1)
print("✓ GIS ACCEPTANCE PASSED — interaction, camera, paint, counts, performance, trace and video archived")
PY
else
  echo "✗ GIS ACCEPTANCE FAILED — no browser archive was produced" >&2
  verdict_rc=1
fi

if [ -n "$source_failure" ]; then exit 2; fi
if [ "$browser_rc" -ne 0 ] || [ "$verdict_rc" -ne 0 ]; then exit 1; fi
