"""Behavioral contract tests for the fail-closed Gate A2 rehearsal wrapper."""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import shlex
import shutil
import stat
import subprocess

REPO = pathlib.Path(__file__).resolve().parents[2]
REHEARSAL = REPO / "scripts" / "demo-rehearsal.sh"


def _run(*args: str | pathlib.Path, cwd: pathlib.Path) -> None:
    subprocess.run([str(arg) for arg in args], cwd=cwd, check=True, capture_output=True, text=True)


def _stub(directory: pathlib.Path, name: str, script: str) -> None:
    path = directory / name
    path.write_text(f"#!/usr/bin/env bash\nset -euo pipefail\n{script}\n", encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


def _candidate(tmp_path: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path]:
    root = tmp_path / "candidate"
    remote = tmp_path / "origin.git"
    _run("git", "init", "--bare", remote, cwd=tmp_path)
    (root / "scripts").mkdir(parents=True)
    (root / "e2e").mkdir()
    shutil.copy2(REHEARSAL, root / "scripts" / "demo-rehearsal.sh")
    script = root / "scripts" / "demo-rehearsal.sh"
    script.write_text(
        script.read_text(encoding="utf-8").replace(
            'EXPECTED_ORIGIN_HTTPS="https://github.com/SubhajL/pwa-bigdata-demo.git"',
            f'EXPECTED_ORIGIN_HTTPS="{remote}"',
        ),
        encoding="utf-8",
    )
    preflight = root / "scripts" / "demo-preflight.sh"
    preflight.write_text(
        '#!/usr/bin/env bash\nset -euo pipefail\ntouch "$PREFLIGHT_MARKER"\n',
        encoding="utf-8",
    )
    preflight.chmod(preflight.stat().st_mode | stat.S_IEXEC)
    verifier = root / "scripts" / "verify-item13-evidence.py"
    verifier.write_text(
        """#!/usr/bin/env python3
import pathlib
import sys

args = dict(zip(sys.argv[2::2], sys.argv[3::2], strict=True))
manifest = pathlib.Path(args["--manifest"])
evidence = pathlib.Path(args["--evidence-dir"])
valid = (
    sys.argv[1] == "verify"
    and manifest.parent == evidence
    and manifest.read_text(encoding="utf-8") == "valid item13 evidence\\n"
    and args["--runtime-url"] == "http://localhost:5173"
)
raise SystemExit(0 if valid else 2)
""",
        encoding="utf-8",
    )
    verifier.chmod(verifier.stat().st_mode | stat.S_IEXEC)
    (root / "tracked.txt").write_text("clean\n", encoding="utf-8")
    _run("git", "init", "-b", "main", cwd=root)
    _run("git", "config", "user.email", "rehearsal@example.test", cwd=root)
    _run("git", "config", "user.name", "Rehearsal Test", cwd=root)
    _run("git", "add", ".", cwd=root)
    _run("git", "commit", "-m", "candidate", cwd=root)
    _run("git", "remote", "add", "origin", remote, cwd=root)
    _run("git", "push", "--set-upstream", "origin", "main", cwd=root)
    return root, remote


def _pnpm_stub(
    stubs: pathlib.Path, *, mutate_source: bool = False, before_archive: str = ":"
) -> None:
    mutation = 'printf "dirty\\n" >> "$CANDIDATE_ROOT/tracked.txt"' if mutate_source else ":"
    _stub(
        stubs,
        "pnpm",
        f"""{mutation}
{before_archive}
python3 - "$REHEARSAL_OUT" "$REHEARSAL_SHA" <<'PY'
import json
import os
import sys

sha = sys.argv[2]
archive = {{
    "schema": "demo-rehearsal/v1",
    "captured_at_utc": "2026-08-10T00:00:00Z",
    "sha": sha,
    "artifact_sha256": "a" * 64,
    "source": {{"clean": True, "branch": "main", "origin_main": sha}},
    "timings": {{
        "trigger_to_area_ms": 1,
        "click_to_drawer_ms": 1,
        "model_critical_ms": 1,
        "recovery_ms": 1,
    }},
    "thresholds": {{
        "trigger_to_area_ms": 30000,
        "click_to_drawer_ms": 30000,
        "model_critical_ms": 30000,
        "recovery_ms": 30000,
    }},
    "result": "passed",
    "breaches": [],
}}
with open(sys.argv[1], "x", encoding="utf-8") as handle:
    json.dump(archive, handle)
PY""",
    )


def _run_rehearsal(
    root: pathlib.Path,
    stubs: pathlib.Path,
    evidence_dir: str | pathlib.Path,
    marker: pathlib.Path,
    **extra_env: str,
) -> subprocess.CompletedProcess[str]:
    evidence_path = pathlib.Path(evidence_dir)
    item13_manifest = evidence_path / "item13-manifest.json"
    if evidence_path.is_absolute():
        try:
            evidence_path.resolve(strict=False).relative_to(root.resolve())
        except ValueError:
            evidence_path.mkdir(parents=True, exist_ok=True)
            if not item13_manifest.exists():
                item13_manifest.write_text("valid item13 evidence\n", encoding="utf-8")
    env = dict(os.environ)
    env.update(
        {
            "PATH": f"{stubs}:{env['PATH']}",
            "EVIDENCE_DIR": str(evidence_dir),
            "PREFLIGHT_MARKER": str(marker),
            "CANDIDATE_ROOT": str(root),
            "ITEM13_EVIDENCE_MANIFEST": str(item13_manifest),
        }
    )
    env.update(extra_env)
    return subprocess.run(
        ["bash", str(root / "scripts" / "demo-rehearsal.sh")],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )


def _assert_refused_before_preflight(
    result: subprocess.CompletedProcess[str], marker: pathlib.Path
) -> None:
    assert result.returncode != 0, result.stdout + result.stderr
    assert not marker.exists(), "rehearsal reached preflight before rejecting source provenance"


def test_refuses_a_noncanonical_origin_before_preflight(tmp_path: pathlib.Path) -> None:
    root, _ = _candidate(tmp_path)
    other = tmp_path / "other.git"
    _run("git", "init", "--bare", other, cwd=tmp_path)
    _run("git", "remote", "set-url", "origin", other, cwd=root)
    stubs, evidence, marker = tmp_path / "stubs", tmp_path / "evidence", tmp_path / "preflight"
    stubs.mkdir()
    _pnpm_stub(stubs)

    result = _run_rehearsal(root, stubs, evidence, marker)

    _assert_refused_before_preflight(result, marker)
    assert "canonical" in result.stdout + result.stderr


def test_fetches_remote_truth_and_refuses_a_stale_candidate(tmp_path: pathlib.Path) -> None:
    root, remote = _candidate(tmp_path)
    publisher = tmp_path / "publisher"
    _run("git", "clone", remote, publisher, cwd=tmp_path)
    _run("git", "config", "user.email", "publisher@example.test", cwd=publisher)
    _run("git", "config", "user.name", "Publisher", cwd=publisher)
    (publisher / "remote.txt").write_text("new remote commit\n", encoding="utf-8")
    _run("git", "add", "remote.txt", cwd=publisher)
    _run("git", "commit", "-m", "advance remote", cwd=publisher)
    _run("git", "push", "origin", "main", cwd=publisher)
    stubs, evidence, marker = tmp_path / "stubs", tmp_path / "evidence", tmp_path / "preflight"
    stubs.mkdir()
    _pnpm_stub(stubs)

    result = _run_rehearsal(root, stubs, evidence, marker)

    _assert_refused_before_preflight(result, marker)
    assert "HEAD == origin/main" in result.stdout + result.stderr


def test_refuses_a_dirty_candidate_before_preflight(tmp_path: pathlib.Path) -> None:
    root, _ = _candidate(tmp_path)
    (root / "tracked.txt").write_text("dirty\n", encoding="utf-8")
    stubs, evidence, marker = tmp_path / "stubs", tmp_path / "evidence", tmp_path / "preflight"
    stubs.mkdir()
    _pnpm_stub(stubs)

    result = _run_rehearsal(root, stubs, evidence, marker)

    _assert_refused_before_preflight(result, marker)
    assert "clean worktree" in result.stdout + result.stderr


def test_requires_valid_item13_evidence_before_preflight(tmp_path: pathlib.Path) -> None:
    root, _ = _candidate(tmp_path)
    stubs, evidence, marker = tmp_path / "stubs", tmp_path / "evidence", tmp_path / "preflight"
    stubs.mkdir()
    _pnpm_stub(stubs)

    missing = _run_rehearsal(
        root, stubs, evidence, marker, ITEM13_EVIDENCE_MANIFEST=""
    )
    _assert_refused_before_preflight(missing, marker)
    assert "ITEM13_EVIDENCE_MANIFEST is required" in missing.stdout + missing.stderr

    manifest = evidence / "item13-manifest.json"
    manifest.write_text("tampered\n", encoding="utf-8")
    invalid = _run_rehearsal(root, stubs, evidence, marker)
    _assert_refused_before_preflight(invalid, marker)
    assert "failed exact-SHA revalidation" in invalid.stdout + invalid.stderr


def test_requires_an_absolute_external_evidence_directory(tmp_path: pathlib.Path) -> None:
    root, _ = _candidate(tmp_path)
    stubs, marker = tmp_path / "stubs", tmp_path / "preflight"
    stubs.mkdir()
    _pnpm_stub(stubs)

    relative = _run_rehearsal(root, stubs, "relative-evidence", marker)
    inside = _run_rehearsal(root, stubs, root / "evidence", marker)
    link = tmp_path / "linked-inside"
    link.symlink_to(root / "linked-target", target_is_directory=True)
    linked_inside = _run_rehearsal(root, stubs, link, marker)

    for result in (relative, inside, linked_inside):
        assert result.returncode != 0, result.stdout + result.stderr
        assert not marker.exists()
    assert "absolute" in relative.stdout + relative.stderr
    assert "outside the worktree" in inside.stdout + inside.stderr
    assert "outside the worktree" in linked_inside.stdout + linked_inside.stderr


def test_refuses_when_the_source_becomes_dirty_during_rehearsal(tmp_path: pathlib.Path) -> None:
    root, _ = _candidate(tmp_path)
    stubs, evidence, marker = tmp_path / "stubs", tmp_path / "evidence", tmp_path / "preflight"
    stubs.mkdir()
    _pnpm_stub(stubs, mutate_source=True)

    result = _run_rehearsal(root, stubs, evidence, marker)

    assert result.returncode == 2, result.stdout + result.stderr
    assert marker.exists()
    assert "became dirty" in result.stdout + result.stderr
    archive_path = next(evidence.glob("rehearsal-*.json"))
    archive = json.loads(archive_path.read_text(encoding="utf-8"))
    assert archive["schema"] == "demo-rehearsal/v2"
    assert archive["result"] == "invalid"
    assert archive["source_before"]["clean"] is True
    assert archive["source_after"]["clean"] is False


def test_invalidates_when_origin_main_advances_during_rehearsal(
    tmp_path: pathlib.Path,
) -> None:
    root, remote = _candidate(tmp_path)
    publisher = tmp_path / "publisher"
    _run("git", "clone", remote, publisher, cwd=tmp_path)
    _run("git", "config", "user.email", "publisher@example.test", cwd=publisher)
    _run("git", "config", "user.name", "Publisher", cwd=publisher)
    (publisher / "advance.txt").write_text("advance\n", encoding="utf-8")
    _run("git", "add", ".", cwd=publisher)
    _run("git", "commit", "-m", "advance during rehearsal", cwd=publisher)
    stubs, evidence, marker = tmp_path / "stubs", tmp_path / "evidence", tmp_path / "preflight"
    stubs.mkdir()
    _pnpm_stub(
        stubs,
        before_archive=(
            f"/usr/bin/git -C {shlex.quote(str(publisher))} push origin main >/dev/null"
        ),
    )

    result = _run_rehearsal(root, stubs, evidence, marker)

    assert result.returncode == 2, result.stdout + result.stderr
    assert marker.exists()
    archive_path = next(evidence.glob("rehearsal-*.json"))
    archive = json.loads(archive_path.read_text(encoding="utf-8"))
    assert archive["result"] == "invalid"
    assert "origin/main changed" in archive["failure_reason"]
    assert archive["source_tool"]["remote_verified_after"] is False


def test_clean_exact_sha_run_writes_only_to_the_external_directory(
    tmp_path: pathlib.Path,
) -> None:
    root, _ = _candidate(tmp_path)
    stubs, evidence, marker = tmp_path / "stubs", tmp_path / "evidence", tmp_path / "preflight"
    stubs.mkdir()
    _pnpm_stub(stubs)

    result = _run_rehearsal(root, stubs, evidence, marker)

    assert result.returncode == 0, result.stdout + result.stderr
    assert marker.exists()
    (archive_path,) = evidence.glob("rehearsal-*.json")
    archive = json.loads(archive_path.read_text(encoding="utf-8"))
    assert archive["schema"] == "demo-rehearsal/v2"
    assert archive["source_before"]["sha"] == archive["source_after"]["sha"]
    assert archive["source_before"]["origin_main"] == archive["sha"]
    assert archive["source_after"]["origin_main"] == archive["sha"]
    assert archive["source_tool"]["git_command_resolved"] == "/usr/bin/git"
    assert archive["item13_evidence"]["manifest_filename"] == "item13-manifest.json"
    assert archive["item13_evidence"]["runtime_url"] == "http://localhost:5173"
    assert archive["item13_evidence"]["manifest_sha256"] == hashlib.sha256(
        (evidence / "item13-manifest.json").read_bytes()
    ).hexdigest()
    status = subprocess.run(
        ["git", "status", "--porcelain"], cwd=root, check=True, capture_output=True, text=True
    ).stdout
    assert status == ""


def test_refuses_rehearsal_out_outside_evidence_dir(tmp_path: pathlib.Path) -> None:
    root, _ = _candidate(tmp_path)
    stubs, evidence, marker = tmp_path / "stubs", tmp_path / "evidence", tmp_path / "preflight"
    stubs.mkdir()
    _pnpm_stub(stubs)

    result = _run_rehearsal(
        root,
        stubs,
        evidence,
        marker,
        REHEARSAL_OUT=str(tmp_path / "other" / "archive.json"),
    )

    _assert_refused_before_preflight(result, marker)
    assert "direct child" in result.stdout + result.stderr


def test_ignores_inherited_git_repository_selection(tmp_path: pathlib.Path) -> None:
    root, _ = _candidate(tmp_path)
    decoy = tmp_path / "decoy"
    decoy.mkdir()
    _run("git", "init", decoy, cwd=tmp_path)
    stubs, evidence, marker = tmp_path / "stubs", tmp_path / "evidence", tmp_path / "preflight"
    stubs.mkdir()
    _pnpm_stub(stubs)

    result = _run_rehearsal(root, stubs, evidence, marker, GIT_DIR=str(decoy / ".git"))

    assert result.returncode == 0, result.stdout + result.stderr
