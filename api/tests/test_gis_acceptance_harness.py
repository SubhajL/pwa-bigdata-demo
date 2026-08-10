"""Behavioral contract for the fail-closed GIS browser-acceptance wrapper."""

# ruff: noqa: E501 -- the embedded JSON-producing shell stub is intentionally literal.

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import shutil
import stat
import subprocess

REPO = pathlib.Path(__file__).resolve().parents[2]
HARNESS = REPO / "scripts" / "demo-gis-acceptance.sh"
PLAYWRIGHT_CONFIG = REPO / "e2e" / "playwright.gis-acceptance.config.ts"
FP = "a" * 64
BUNDLE = "b" * 64


def _run(*args: str | pathlib.Path, cwd: pathlib.Path) -> None:
    subprocess.run(
        [str(value) for value in args], cwd=cwd, check=True, capture_output=True, text=True
    )


def _stub(directory: pathlib.Path, name: str, body: str) -> None:
    path = directory / name
    path.write_text(f"#!/usr/bin/env bash\nset -euo pipefail\n{body}\n", encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


def _candidate(tmp_path: pathlib.Path) -> pathlib.Path:
    root, remote = tmp_path / "candidate", tmp_path / "origin.git"
    _run("git", "init", "--bare", remote, cwd=tmp_path)
    (root / "scripts").mkdir(parents=True)
    (root / "e2e").mkdir()
    shutil.copy2(HARNESS, root / "scripts" / HARNESS.name)
    script = root / "scripts" / HARNESS.name
    script.write_text(
        script.read_text(encoding="utf-8").replace(
            'EXPECTED_ORIGIN_HTTPS="https://github.com/SubhajL/pwa-bigdata-demo.git"',
            f'EXPECTED_ORIGIN_HTTPS="{remote}"',
        ),
        encoding="utf-8",
    )
    preflight = root / "scripts" / "demo-preflight.sh"
    preflight.write_text(
        '#!/usr/bin/env bash\nset -euo pipefail\ntouch "$PREFLIGHT_MARKER"\n', encoding="utf-8"
    )
    preflight.chmod(preflight.stat().st_mode | stat.S_IEXEC)
    (root / "tracked.txt").write_text("clean\n", encoding="utf-8")
    _run("git", "init", "-b", "main", cwd=root)
    _run("git", "config", "user.email", "gis@example.test", cwd=root)
    _run("git", "config", "user.name", "GIS Test", cwd=root)
    _run("git", "add", ".", cwd=root)
    _run("git", "commit", "-m", "candidate", cwd=root)
    _run("git", "remote", "add", "origin", remote, cwd=root)
    _run("git", "push", "--set-upstream", "origin", "main", cwd=root)
    return root


def _pnpm_stub(
    stubs: pathlib.Path,
    *,
    mutate: bool = False,
    write_archive: bool = True,
    write_trace: bool = True,
    write_video: bool = True,
) -> None:
    mutation = 'printf "dirty\\n" >> "$CANDIDATE_ROOT/tracked.txt"' if mutate else ":"
    trace = (
        'printf trace > "$GIS_ACCEPTANCE_ARTIFACT_DIR/run/trace.zip"'
        if write_trace
        else ":"
    )
    video = (
        'printf video > "$GIS_ACCEPTANCE_ARTIFACT_DIR/run/video.webm"'
        if write_video
        else ":"
    )
    archive_guard = ":" if write_archive else "exit 0"
    _stub(
        stubs,
        "pnpm",
        f"""{mutation}
mkdir -p "$GIS_ACCEPTANCE_ARTIFACT_DIR/run"
{trace}
{video}
{archive_guard}
/usr/bin/python3 - "$GIS_ACCEPTANCE_OUT" "$GIS_ACCEPTANCE_SHA" <<'PY'
import json, sys
archive = {{
  "schema": "demo-gis-acceptance/v1", "sha": sys.argv[2], "captured_at_utc": "2026-08-10T00:00:00Z",
  "source_fingerprint_sha256": "{FP}", "approved_bundle_sha256": "{BUNDLE}",
  "metrics": {{"warm_first_useful_render_ms": 1, "max_interaction_long_task_ms": 0, "p95_input_to_next_paint_ms": 1}},
  "counts": {{"focus_expected": 19, "focus_payload_rows": 19, "focus_rendered": 19, "full_expected": 9273, "full_payload_rows": 9273, "full_rendered": 100}},
  "checks": {{"wheel_zoom": True, "drag_pan": True, "zoom_limits": True, "reset_fit": True, "twenty_cycles": True, "resize_1280x720": True, "resize_1920x1080": True, "incident_camera_stable": True, "canvas_identity_stable": True, "no_console_or_webgl_errors": True, "complete_incident_journey": True}},
  "cycle_count": 20, "samples": {{"interaction_long_task_ms": [], "input_to_next_paint_ms": [1]}},
  "runtime_errors": [], "environment": {{"user_agent": "test", "platform": "test", "hardware_concurrency": 1, "device_memory_gb": None, "viewport_targets": ["1280x720", "1920x1080"]}},
  "budgets": {{"warm_first_useful_render_ms": 2000, "max_interaction_long_task_ms": 100, "p95_input_to_next_paint_ms": 50}},
  "breaches": [], "result": "passed"
}}
with open(sys.argv[1], "x", encoding="utf-8") as handle: json.dump(archive, handle)
PY""",
    )


def _invoke(
    root: pathlib.Path, tmp_path: pathlib.Path, **overrides: str
) -> subprocess.CompletedProcess[str]:
    stubs, evidence = tmp_path / "stubs", tmp_path / "evidence"
    stubs.mkdir(exist_ok=True)
    if not (stubs / "pnpm").exists():
        _pnpm_stub(stubs)
    evidence.mkdir(exist_ok=True)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "source": {"fingerprint_sha256": FP},
                "datasets": {"map-ta-phut": {"feature_count": 19}, "full": {"feature_count": 9273}},
            }
        ),
        encoding="utf-8",
    )
    env = dict(os.environ)
    env.update(
        {
            "PATH": f"{stubs}:{env['PATH']}",
            "EVIDENCE_DIR": str(evidence),
            "PREFLIGHT_MARKER": str(tmp_path / "preflight"),
            "CANDIDATE_ROOT": str(root),
            "PIPE_GIS_ENABLED": "1",
            "PIPE_GIS_APPROVED_SOURCE_FINGERPRINT": FP,
            "PIPE_GIS_APPROVED_BUNDLE_SHA256": BUNDLE,
            "CONFIRM_GIS_EVIDENCE_RETENTION": "1",
            "GIS_ACCEPTANCE_TEST_MODE": "1",
            "GIS_MANIFEST_URL": manifest.as_uri(),
        }
    )
    env.update(overrides)
    return subprocess.run(
        ["bash", str(root / "scripts" / HARNESS.name)],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_gis_acceptance_uses_native_browser_identity() -> None:
    """Presentation evidence must not emulate another operating system's browser identity."""
    config = PLAYWRIGHT_CONFIG.read_text(encoding="utf-8")

    assert 'devices["Desktop Chrome"]' not in config
    assert "import { defineConfig, devices }" not in config
    assert "userAgent:" not in config
    assert "viewport: { width: 1280, height: 720 }" in config


def test_requires_activation_and_retention_approvals_before_preflight(
    tmp_path: pathlib.Path,
) -> None:
    root = _candidate(tmp_path)
    result = _invoke(root, tmp_path, PIPE_GIS_ENABLED="0", CONFIRM_GIS_EVIDENCE_RETENTION="0")
    assert result.returncode != 0
    assert not (tmp_path / "preflight").exists()
    assert "PIPE_GIS_ENABLED=1" in result.stdout + result.stderr


def test_requires_an_absolute_external_evidence_directory(tmp_path: pathlib.Path) -> None:
    root = _candidate(tmp_path)
    result = _invoke(root, tmp_path, EVIDENCE_DIR="relative")
    assert result.returncode != 0
    assert not (tmp_path / "preflight").exists()
    assert "absolute" in result.stdout + result.stderr


def test_refuses_noncanonical_or_dirty_source_before_preflight(tmp_path: pathlib.Path) -> None:
    root = _candidate(tmp_path)
    other = tmp_path / "other.git"
    _run("git", "init", "--bare", other, cwd=tmp_path)
    _run("git", "remote", "set-url", "origin", other, cwd=root)
    noncanonical = _invoke(root, tmp_path)
    assert noncanonical.returncode != 0
    assert "canonical" in noncanonical.stdout + noncanonical.stderr
    assert not (tmp_path / "preflight").exists()

    dirty_case = tmp_path / "dirty-case"
    dirty_case.mkdir()
    root = _candidate(dirty_case)
    (root / "tracked.txt").write_text("dirty\n", encoding="utf-8")
    dirty = _invoke(root, dirty_case)
    assert dirty.returncode != 0
    assert "clean worktree" in dirty.stdout + dirty.stderr
    assert not (tmp_path / "dirty-case" / "preflight").exists()


def test_refuses_symlinked_in_worktree_evidence_and_invalid_test_mode(
    tmp_path: pathlib.Path,
) -> None:
    root = _candidate(tmp_path)
    inside = root / "evidence"
    link = tmp_path / "evidence-link"
    link.symlink_to(inside, target_is_directory=True)
    linked = _invoke(root, tmp_path, EVIDENCE_DIR=str(link))
    assert linked.returncode != 0
    assert "outside the worktree" in linked.stdout + linked.stderr
    assert not (tmp_path / "preflight").exists()

    invalid_mode = _invoke(root, tmp_path, GIS_ACCEPTANCE_TEST_MODE="true")
    assert invalid_mode.returncode != 0
    assert "exactly 0 or 1" in invalid_mode.stdout + invalid_mode.stderr
    assert not (tmp_path / "preflight").exists()


def test_clean_run_archives_trace_video_hashes_and_exact_source(tmp_path: pathlib.Path) -> None:
    root = _candidate(tmp_path)
    result = _invoke(root, tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    archives = list((tmp_path / "evidence").glob("gis-acceptance-*.json"))
    assert len(archives) == 1
    archive = json.loads(archives[0].read_text(encoding="utf-8"))
    assert archive["schema"] == "demo-gis-acceptance/v2-test"
    assert archive["result"] == "passed"
    assert archive["source_before"]["sha"] == archive["source_after"]["sha"] == archive["sha"]
    assert {item["kind"] for item in archive["artifacts"]} == {"trace", "video"}
    assert all(len(item["sha256"]) == 64 for item in archive["artifacts"])
    checksum_files = list((tmp_path / "evidence").glob("gis-acceptance-*-SHA256SUMS"))
    assert len(checksum_files) == 1
    checksums = checksum_files[0].read_text(encoding="utf-8")
    assert archives[0].name in checksums
    assert "trace.zip" in checksums
    assert "video.webm" in checksums
    assert archive["browser_tool"]["launcher_resolved"].endswith("pnpm")
    assert archive["evidence_tool"]["python_command_resolved"] == "/usr/bin/python3"
    assert len(archive["evidence_tool"]["python_sha256"]) == 64
    checksum_by_path = {
        relative: digest
        for line in checksums.splitlines()
        for digest, relative in [line.split("  ", maxsplit=1)]
    }
    artifact_dir = next((tmp_path / "evidence").glob("gis-acceptance-*-artifacts"))
    assert checksum_by_path[archives[0].name] == hashlib.sha256(archives[0].read_bytes()).hexdigest()
    for item in archive["artifacts"]:
        relative = f"{artifact_dir.name}/{item['path']}"
        assert checksum_by_path[relative] == hashlib.sha256(
            (artifact_dir / item["path"]).read_bytes()
        ).hexdigest()


def test_path_forged_python_cannot_intercept_evidence_finalization(tmp_path: pathlib.Path) -> None:
    root = _candidate(tmp_path)
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    _pnpm_stub(stubs)
    _stub(stubs, "python3", 'echo "ambient python invoked" >&2; exit 91')
    result = _invoke(root, tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    archive = json.loads(
        next((tmp_path / "evidence").glob("gis-acceptance-*.json")).read_text(encoding="utf-8")
    )
    assert archive["evidence_tool"]["python_command_resolved"] == "/usr/bin/python3"


def test_source_mutation_makes_browser_output_invalid(tmp_path: pathlib.Path) -> None:
    root = _candidate(tmp_path)
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    _pnpm_stub(stubs, mutate=True)
    result = _invoke(root, tmp_path)
    assert result.returncode != 0
    archive = json.loads(
        next((tmp_path / "evidence").glob("gis-acceptance-*.json")).read_text(encoding="utf-8")
    )
    assert archive["result"] == "invalid"
    assert archive["source_after"]["clean"] is False


def test_missing_browser_archive_is_preserved_as_invalid_evidence(
    tmp_path: pathlib.Path,
) -> None:
    root = _candidate(tmp_path)
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    _pnpm_stub(stubs, write_archive=False)
    result = _invoke(root, tmp_path)
    assert result.returncode != 0
    archive_path = next((tmp_path / "evidence").glob("gis-acceptance-*.json"))
    archive = json.loads(archive_path.read_text(encoding="utf-8"))
    assert archive["result"] == "invalid"
    assert "browser archive was not produced" in archive["failure_reason"]
    assert list((tmp_path / "evidence").glob("gis-acceptance-*-SHA256SUMS"))


def test_missing_video_invalidates_an_otherwise_passing_browser_archive(
    tmp_path: pathlib.Path,
) -> None:
    root = _candidate(tmp_path)
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    _pnpm_stub(stubs, write_video=False)
    result = _invoke(root, tmp_path)
    assert result.returncode != 0
    archive_path = next((tmp_path / "evidence").glob("gis-acceptance-*.json"))
    archive = json.loads(archive_path.read_text(encoding="utf-8"))
    assert archive["result"] == "invalid"
    assert "video.webm missing" in archive["failure_reason"]


def test_missing_trace_invalidates_an_otherwise_passing_browser_archive(
    tmp_path: pathlib.Path,
) -> None:
    root = _candidate(tmp_path)
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    _pnpm_stub(stubs, write_trace=False)
    result = _invoke(root, tmp_path)
    assert result.returncode != 0
    archive_path = next((tmp_path / "evidence").glob("gis-acceptance-*.json"))
    archive = json.loads(archive_path.read_text(encoding="utf-8"))
    assert archive["result"] == "invalid"
    assert "trace.zip missing" in archive["failure_reason"]
