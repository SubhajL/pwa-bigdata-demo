"""Contract tests for literal Chrome DevTools item-1.3 evidence."""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import zlib
from typing import Any

import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts" / "lib"))

from item13_har_evidence import EvidenceError, verify_and_write, verify_manifest  # noqa: E402

SHA = "a" * 40
SOURCE_SNAPSHOT = {
    "sha": SHA,
    "origin_main": SHA,
    "origin_url": "https://github.com/SubhajL/pwa-bigdata-demo.git",
    "branch": "HEAD",
    "clean": True,
    "git_command_resolved": "/usr/bin/git",
}
TARGET = "http://localhost:8000/api/telemetry/P-2/latest"
REQUIRED_FIELDS = {"asset_id", "ts", "signal", "value", "run_id", "simulated"}


def _png(path: pathlib.Path, width: int = 1280, height: int = 720) -> None:
    def chunk(kind: bytes, payload: bytes) -> bytes:
        checksum = zlib.crc32(kind + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", checksum)

    row = b"\x00" + (b"\xff\xff\xff" * width)
    payload = zlib.compress(row * height)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", payload)
        + chunk(b"IEND", b"")
    )


def _entry(
    index: int,
    *,
    method: str = "GET",
    url: str = TARGET,
    status: int = 200,
    elapsed_ms: float = 100.0,
    server_timing: str | None = "db;dur=12.5",
    body_update: dict[str, Any] | None = None,
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "asset_id": "P-2",
        "ts": f"2026-08-10T03:00:0{index}+00:00",
        "signal": "pressure",
        "value": 3.2,
        "run_id": f"run-{index}",
        "simulated": True,
        "session_token": "response-secret",
    }
    if body_update:
        body.update(body_update)
    headers = [{"name": "content-type", "value": "application/json"}]
    if server_timing is not None:
        headers.append({"name": "Server-Timing", "value": server_timing})
    headers.append({"name": "Set-Cookie", "value": "sid=response-cookie"})
    return {
        "startedDateTime": f"2026-08-10T03:00:0{index}.000Z",
        "time": elapsed_ms,
        "request": {
            "method": method,
            "url": url,
            "httpVersion": "HTTP/1.1",
            "headers": [
                {"name": "Accept", "value": "application/json"},
                {"name": "Cookie", "value": "sid=request-cookie"},
                {"name": "Authorization", "value": "Bearer request-secret"},
            ],
            "cookies": [{"name": "sid", "value": "request-cookie"}],
            "queryString": [],
            "headersSize": -1,
            "bodySize": 0,
        },
        "response": {
            "status": status,
            "statusText": "OK",
            "httpVersion": "HTTP/1.1",
            "headers": headers,
            "cookies": [{"name": "sid", "value": "response-cookie"}],
            "content": {
                "size": 200,
                "mimeType": "application/json",
                "text": json.dumps(body),
            },
            "redirectURL": "",
            "headersSize": -1,
            "bodySize": 200,
        },
        "cache": {},
        "timings": {"send": 1, "wait": elapsed_ms - 2, "receive": 1},
    }


def _capture(
    tmp_path: pathlib.Path,
    entries: list[dict[str, Any]] | None = None,
) -> tuple[pathlib.Path, pathlib.Path, pathlib.Path, pathlib.Path]:
    tmp_path.mkdir(parents=True, exist_ok=True)
    raw = tmp_path / "raw.har"
    evidence = tmp_path / "evidence"
    evidence.mkdir(exist_ok=True)
    headers = evidence / "devtools-headers.png"
    timing = evidence / "devtools-timing.png"
    _png(headers)
    _png(timing)
    har = {
        "log": {
            "version": "1.2",
            "creator": {"name": "Chrome", "version": "140.0.0.0"},
            "entries": entries if entries is not None else [_entry(i) for i in range(5)],
        }
    }
    raw.write_text(json.dumps(har), encoding="utf-8")
    return raw, evidence, headers, timing


def _cli_candidate(tmp_path: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path, str]:
    root = tmp_path / "candidate"
    remote = tmp_path / "origin.git"
    (root / "scripts" / "lib").mkdir(parents=True)
    shutil.copy2(REPO / "scripts" / "verify-item13-evidence.py", root / "scripts")
    shutil.copy2(
        REPO / "scripts" / "lib" / "item13_har_evidence.py", root / "scripts" / "lib"
    )
    cli = root / "scripts" / "verify-item13-evidence.py"
    cli.write_text(
        cli.read_text(encoding="utf-8").replace(
            'EXPECTED_ORIGIN_HTTPS = "https://github.com/SubhajL/pwa-bigdata-demo.git"',
            f'EXPECTED_ORIGIN_HTTPS = "{remote}"',
        ),
        encoding="utf-8",
    )
    (root / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
    for command, cwd in (
        (["git", "init", "--bare", str(remote)], tmp_path),
        (["git", "init", "-b", "main"], root),
        (["git", "config", "user.email", "item13@example.test"], root),
        (["git", "config", "user.name", "Item 1.3 Test"], root),
        (["git", "add", "."], root),
        (["git", "commit", "-m", "candidate"], root),
        (["git", "remote", "add", "origin", str(remote)], root),
        (["git", "push", "--set-upstream", "origin", "main"], root),
    ):
        subprocess.run(command, cwd=cwd, check=True, capture_output=True, text=True)
    sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True
    ).stdout.strip()
    return root, cli, sha


def _cli_capture_args(
    cli: pathlib.Path,
    raw: pathlib.Path,
    evidence: pathlib.Path,
    headers: pathlib.Path,
    timing: pathlib.Path,
    sha: str,
) -> list[str]:
    return [
        sys.executable,
        str(cli),
        "capture",
        "--har",
        str(raw),
        "--evidence-dir",
        str(evidence),
        "--headers-screenshot",
        str(headers),
        "--timing-screenshot",
        str(timing),
        "--chrome-version",
        "140.0.0.0",
        "--captured-at",
        "2026-08-10T10:00:00+07:00",
        "--timezone",
        "Asia/Bangkok",
        "--sha",
        sha,
        "--runtime-url",
        "http://localhost:8000",
        "--screenshots-reviewed-redacted",
    ]


def _verify(
    tmp_path: pathlib.Path,
    *,
    entries: list[dict[str, Any]] | None = None,
    **overrides: Any,
) -> tuple[dict[str, Any], pathlib.Path, pathlib.Path]:
    raw, evidence, headers, timing = _capture(tmp_path, entries)
    kwargs: dict[str, Any] = {
        "raw_har": raw,
        "evidence_dir": evidence,
        "headers_screenshot": headers,
        "timing_screenshot": timing,
        "browser_name": "Google Chrome",
        "browser_version": "140.0.0.0",
        "captured_at": "2026-08-10T10:00:00+07:00",
        "timezone_name": "Asia/Bangkok",
        "sha": SHA,
        "runtime_url": "http://localhost:8000",
        "candidate_root": REPO,
        "screenshots_reviewed_redacted": True,
        "source_snapshotter": lambda: SOURCE_SNAPSHOT.copy(),
    }
    kwargs.update(overrides)
    manifest_path = verify_and_write(**kwargs)
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    sanitized_path = evidence / manifest["artifacts"]["sanitized_har"]["filename"]
    return manifest, manifest_path, sanitized_path


def test_writes_minimized_redacted_har_and_manifest(tmp_path: pathlib.Path) -> None:
    manifest, _, sanitized_path = _verify(tmp_path)

    assert manifest["schema"] == "item-1.3-devtools/v1"
    assert manifest["result"] == "passed"
    assert manifest["source"]["before"]["sha"] == SHA
    assert manifest["source"]["after"] == manifest["source"]["before"]
    assert manifest["browser"] == {"name": "Google Chrome", "version": "140.0.0.0"}
    assert manifest["capture"]["timezone"] == "Asia/Bangkok"
    assert manifest["capture"]["runtime_url"] == "http://localhost:8000"
    assert manifest["checks"]["entry_count"] == 5
    assert manifest["checks"]["mean_ms"] == 100.0
    assert manifest["checks"]["budget_ms"] == 500
    assert set(manifest["checks"]["response_fields"]) == REQUIRED_FIELDS
    assert {shot["surface"] for shot in manifest["artifacts"]["screenshots"]} == {
        "headers",
        "timing",
    }
    sanitized_bytes = sanitized_path.read_bytes()
    assert (
        hashlib.sha256(sanitized_bytes).hexdigest()
        == manifest["artifacts"]["sanitized_har"]["sha256"]
    )
    lowered = sanitized_bytes.lower()
    for secret in (
        b"cookie",
        b"authorization",
        b"request-secret",
        b"response-secret",
        b"session_token",
    ):
        assert secret not in lowered
    sanitized = json.loads(sanitized_bytes)
    assert len(sanitized["log"]["entries"]) == 5
    assert (
        set(json.loads(sanitized["log"]["entries"][0]["response"]["content"]["text"]))
        == REQUIRED_FIELDS
    )


@pytest.mark.parametrize(
    ("entries", "message"),
    [
        ([_entry(i) for i in range(4)], "at least five"),
        ([_entry(i, method="POST") for i in range(5)], "GET"),
        ([_entry(i, status=204) for i in range(5)], "HTTP 200"),
        ([_entry(i, elapsed_ms=500.01) for i in range(5)], "mean"),
        ([_entry(i, server_timing=None) for i in range(5)], "Server-Timing"),
        ([_entry(i, body_update={"asset_id": "P-3"}) for i in range(5)], "asset_id"),
        ([_entry(i, body_update={"simulated": False}) for i in range(5)], "simulated"),
    ],
)
def test_rejects_invalid_matching_entries(
    tmp_path: pathlib.Path, entries: list[dict[str, Any]], message: str
) -> None:
    with pytest.raises(EvidenceError, match=message):
        _verify(tmp_path, entries=entries)


def test_mean_budget_is_inclusive_and_uses_all_exact_matches(tmp_path: pathlib.Path) -> None:
    entries = [_entry(i, elapsed_ms=500.0) for i in range(5)]
    entries.append(_entry(6, elapsed_ms=500.01))

    with pytest.raises(EvidenceError, match="mean"):
        _verify(tmp_path, entries=entries)

    manifest, _, _ = _verify(
        tmp_path / "boundary", entries=[_entry(i, elapsed_ms=500.0) for i in range(5)]
    )
    assert manifest["checks"]["mean_ms"] == 500.0


def test_query_variant_does_not_count_as_the_exact_endpoint(tmp_path: pathlib.Path) -> None:
    entries = [_entry(i) for i in range(4)]
    entries.append(_entry(5, url=f"{TARGET}?limit=1"))

    with pytest.raises(EvidenceError, match="at least five"):
        _verify(tmp_path, entries=entries)


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"browser_name": "Chromium"}, "Google Chrome"),
        ({"browser_version": "unknown"}, "browser version"),
        ({"captured_at": "2026-08-10T10:00:00"}, "UTC offset"),
        ({"timezone_name": "Not/AZone"}, "timezone"),
        ({"runtime_url": "http://user:password@localhost:8000"}, "credentials"),
        ({"screenshots_reviewed_redacted": False}, "reviewed"),
    ],
)
def test_rejects_unverifiable_capture_metadata(
    tmp_path: pathlib.Path, overrides: dict[str, Any], message: str
) -> None:
    with pytest.raises(EvidenceError, match=message):
        _verify(tmp_path, **overrides)


def test_requires_readable_external_screenshots(tmp_path: pathlib.Path) -> None:
    raw, evidence, headers, timing = _capture(tmp_path)
    _png(headers, width=640, height=480)

    with pytest.raises(EvidenceError, match="1280x720"):
        verify_and_write(
            raw_har=raw,
            evidence_dir=evidence,
            headers_screenshot=headers,
            timing_screenshot=timing,
            browser_name="Google Chrome",
            browser_version="140.0.0.0",
            captured_at="2026-08-10T10:00:00+07:00",
            timezone_name="Asia/Bangkok",
            sha=SHA,
            runtime_url="http://localhost:8000",
            candidate_root=REPO,
            screenshots_reviewed_redacted=True,
            source_snapshotter=lambda: SOURCE_SNAPSHOT.copy(),
        )


def test_rejects_a_truncated_png_with_only_dimensions(tmp_path: pathlib.Path) -> None:
    raw, evidence, headers, timing = _capture(tmp_path)
    headers.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + struct.pack(">I", 13)
        + b"IHDR"
        + struct.pack(">II", 1280, 720)
        + b"\x08\x02\x00\x00\x00"
    )

    with pytest.raises(EvidenceError, match="valid PNG"):
        verify_and_write(
            raw_har=raw,
            evidence_dir=evidence,
            headers_screenshot=headers,
            timing_screenshot=timing,
            browser_name="Google Chrome",
            browser_version="140.0.0.0",
            captured_at="2026-08-10T10:00:00+07:00",
            timezone_name="Asia/Bangkok",
            sha=SHA,
            runtime_url="http://localhost:8000",
            candidate_root=REPO,
            screenshots_reviewed_redacted=True,
            source_snapshotter=lambda: SOURCE_SNAPSHOT.copy(),
        )


def test_refuses_evidence_inside_candidate_and_raw_har_inside_evidence(
    tmp_path: pathlib.Path,
) -> None:
    with pytest.raises(EvidenceError, match="outside the candidate"):
        _verify(tmp_path, evidence_dir=REPO / "evidence")
    with pytest.raises(EvidenceError, match="raw HAR must resolve outside the candidate"):
        _verify(tmp_path / "raw-candidate", raw_har=REPO / "temporary-item13.har")

    raw, evidence, headers, timing = _capture(tmp_path / "raw-inside")
    inside_raw = evidence / raw.name
    raw.replace(inside_raw)
    with pytest.raises(EvidenceError, match="raw HAR must remain outside"):
        verify_and_write(
            raw_har=inside_raw,
            evidence_dir=evidence,
            headers_screenshot=headers,
            timing_screenshot=timing,
            browser_name="Google Chrome",
            browser_version="140.0.0.0",
            captured_at="2026-08-10T10:00:00+07:00",
            timezone_name="Asia/Bangkok",
            sha=SHA,
            runtime_url="http://localhost:8000",
            candidate_root=REPO,
            screenshots_reviewed_redacted=True,
            source_snapshotter=lambda: SOURCE_SNAPSHOT.copy(),
        )


def test_refuses_to_clobber_verified_output(tmp_path: pathlib.Path) -> None:
    _verify(tmp_path)

    with pytest.raises(EvidenceError, match="already exists"):
        _verify(tmp_path)


def test_revalidates_final_artifact_hashes_and_exact_sha(tmp_path: pathlib.Path) -> None:
    manifest, manifest_path, sanitized_path = _verify(tmp_path)
    evidence = manifest_path.parent

    verified = verify_manifest(
        manifest_path=manifest_path,
        evidence_dir=evidence,
        candidate_root=REPO,
        expected_sha=SHA,
        expected_runtime_url="http://localhost:8000",
    )
    assert verified["result"] == "passed"

    sanitized_path.write_text("tampered\n", encoding="utf-8")
    with pytest.raises(EvidenceError, match="hash mismatch"):
        verify_manifest(
            manifest_path=manifest_path,
            evidence_dir=evidence,
            candidate_root=REPO,
            expected_sha=SHA,
            expected_runtime_url="http://localhost:8000",
        )

    assert manifest["source"]["before"]["sha"] == SHA
    with pytest.raises(EvidenceError, match="exact origin/main"):
        verify_manifest(
            manifest_path=manifest_path,
            evidence_dir=evidence,
            candidate_root=REPO,
            expected_sha="b" * 40,
            expected_runtime_url="http://localhost:8000",
        )


@pytest.mark.parametrize(
    ("section", "key", "value"),
    [
        ("checks", "method", "POST"),
        ("checks", "budget_ms", 999),
        ("checks", "statuses", [200, 200]),
        ("checks", "response_fields", ["asset_id"]),
        ("capture", "endpoint", "/api/other"),
    ],
)
def test_revalidation_rejects_tampered_manifest_claims(
    tmp_path: pathlib.Path, section: str, key: str, value: Any
) -> None:
    manifest, manifest_path, _ = _verify(tmp_path)
    manifest[section][key] = value
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(EvidenceError, match="manifest contract"):
        verify_manifest(
            manifest_path=manifest_path,
            evidence_dir=manifest_path.parent,
            candidate_root=REPO,
            expected_sha=SHA,
            expected_runtime_url="http://localhost:8000",
        )


def test_revalidation_rejects_nonminimal_sanitized_har(tmp_path: pathlib.Path) -> None:
    manifest, manifest_path, sanitized_path = _verify(tmp_path)
    sanitized = json.loads(sanitized_path.read_text(encoding="utf-8"))
    sanitized["log"]["entries"].append(
        {
            "request": {
                "method": "GET",
                "url": "http://localhost:8000/unrelated",
                "headers": [{"name": "Cookie", "value": "secret"}],
            }
        }
    )
    sanitized_path.write_text(json.dumps(sanitized), encoding="utf-8")
    manifest["artifacts"]["sanitized_har"]["sha256"] = hashlib.sha256(
        sanitized_path.read_bytes()
    ).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(EvidenceError, match="minimal sanitized HAR"):
        verify_manifest(
            manifest_path=manifest_path,
            evidence_dir=manifest_path.parent,
            candidate_root=REPO,
            expected_sha=SHA,
            expected_runtime_url="http://localhost:8000",
        )


def test_revalidation_rejects_a_rehashed_over_budget_har(tmp_path: pathlib.Path) -> None:
    manifest, manifest_path, sanitized_path = _verify(tmp_path)
    sanitized = json.loads(sanitized_path.read_text(encoding="utf-8"))
    for entry in sanitized["log"]["entries"]:
        entry["time"] = 600.0
    sanitized_path.write_text(json.dumps(sanitized), encoding="utf-8")
    manifest["checks"]["round_trip_ms"] = [600.0] * 5
    manifest["checks"]["mean_ms"] = 600.0
    manifest["artifacts"]["sanitized_har"]["sha256"] = hashlib.sha256(
        sanitized_path.read_bytes()
    ).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(EvidenceError, match="500 ms mean budget"):
        verify_manifest(
            manifest_path=manifest_path,
            evidence_dir=manifest_path.parent,
            candidate_root=REPO,
            expected_sha=SHA,
            expected_runtime_url="http://localhost:8000",
        )


def test_revalidation_rejects_an_artifact_symlink_escape(tmp_path: pathlib.Path) -> None:
    _, manifest_path, sanitized_path = _verify(tmp_path)
    outside = tmp_path / "outside-sanitized.har"
    sanitized_path.replace(outside)
    sanitized_path.symlink_to(outside)

    with pytest.raises(EvidenceError, match="regular file inside"):
        verify_manifest(
            manifest_path=manifest_path,
            evidence_dir=manifest_path.parent,
            candidate_root=REPO,
            expected_sha=SHA,
            expected_runtime_url="http://localhost:8000",
        )


def test_capture_removes_outputs_when_source_changes_before_final_check(
    tmp_path: pathlib.Path,
) -> None:
    raw, evidence, headers, timing = _capture(tmp_path)
    changed = {**SOURCE_SNAPSHOT, "branch": "changed-during-capture"}
    snapshots = iter([SOURCE_SNAPSHOT.copy(), SOURCE_SNAPSHOT.copy(), changed])

    with pytest.raises(EvidenceError, match="current canonical source"):
        verify_and_write(
            raw_har=raw,
            evidence_dir=evidence,
            headers_screenshot=headers,
            timing_screenshot=timing,
            browser_name="Google Chrome",
            browser_version="140.0.0.0",
            captured_at="2026-08-10T10:00:00+07:00",
            timezone_name="Asia/Bangkok",
            sha=SHA,
            runtime_url="http://localhost:8000",
            candidate_root=REPO,
            screenshots_reviewed_redacted=True,
            source_snapshotter=lambda: next(snapshots),
        )

    assert list(evidence.glob("item13-*")) == []


def test_cli_capture_and_verify_modes_are_wired(tmp_path: pathlib.Path) -> None:
    raw, evidence, headers, timing = _capture(tmp_path / "capture")
    candidate, cli, candidate_sha = _cli_candidate(tmp_path)
    decoy = tmp_path / "decoy"
    subprocess.run(["git", "init", str(decoy)], check=True, capture_output=True, text=True)
    poisoned_env = {**os.environ, "GIT_DIR": str(decoy / ".git")}
    capture = subprocess.run(
        _cli_capture_args(cli, raw, evidence, headers, timing, candidate_sha),
        cwd=candidate,
        env=poisoned_env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert capture.returncode == 0, capture.stdout + capture.stderr
    manifest = pathlib.Path(capture.stdout.strip())
    assert manifest.is_file()

    verified = subprocess.run(
        [
            sys.executable,
            str(cli),
            "verify",
            "--manifest",
            str(manifest),
            "--evidence-dir",
            str(evidence),
            "--sha",
            candidate_sha,
            "--runtime-url",
            "http://localhost:8000",
        ],
        cwd=candidate,
        env=poisoned_env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert verified.returncode == 0, verified.stdout + verified.stderr
    assert verified.stdout.strip() == str(manifest)

    wrong_sha = subprocess.run(
        [
            sys.executable,
            str(cli),
            "verify",
            "--manifest",
            str(manifest),
            "--evidence-dir",
            str(evidence),
            "--sha",
            "b" * 40,
            "--runtime-url",
            "http://localhost:8000",
        ],
        cwd=candidate,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert wrong_sha.returncode == 2
    assert "current candidate HEAD" in wrong_sha.stderr


def test_cli_refuses_dirty_noncanonical_and_stale_candidates(tmp_path: pathlib.Path) -> None:
    dirty_root, dirty_cli, dirty_sha = _cli_candidate(tmp_path / "dirty")
    raw, evidence, headers, timing = _capture(tmp_path / "dirty-capture")
    (dirty_root / ".gitignore").write_text("dirty\n", encoding="utf-8")
    dirty = subprocess.run(
        _cli_capture_args(dirty_cli, raw, evidence, headers, timing, dirty_sha),
        cwd=dirty_root,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert dirty.returncode == 2
    assert "clean candidate" in dirty.stderr

    other_root, other_cli, other_sha = _cli_candidate(tmp_path / "noncanonical")
    other_remote = tmp_path / "other.git"
    subprocess.run(
        ["git", "init", "--bare", str(other_remote)],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["git", "remote", "set-url", "origin", str(other_remote)],
        cwd=other_root,
        check=True,
    )
    noncanonical = subprocess.run(
        _cli_capture_args(other_cli, raw, evidence, headers, timing, other_sha),
        cwd=other_root,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert noncanonical.returncode == 2
    assert "canonical GitHub origin" in noncanonical.stderr

    stale_root, stale_cli, stale_sha = _cli_candidate(tmp_path / "stale")
    stale_remote = tmp_path / "stale" / "origin.git"
    publisher = tmp_path / "publisher"
    subprocess.run(
        ["git", "clone", str(stale_remote), str(publisher)],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["git", "config", "user.email", "publisher@example.test"], cwd=publisher, check=True
    )
    subprocess.run(
        ["git", "config", "user.name", "Publisher"], cwd=publisher, check=True
    )
    (publisher / "advance.txt").write_text("advance\n", encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=publisher, check=True)
    subprocess.run(["git", "commit", "-m", "advance"], cwd=publisher, check=True)
    subprocess.run(["git", "push", "origin", "main"], cwd=publisher, check=True)
    stale = subprocess.run(
        _cli_capture_args(stale_cli, raw, evidence, headers, timing, stale_sha),
        cwd=stale_root,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert stale.returncode == 2
    assert "freshly fetched origin/main" in stale.stderr


def test_makefile_exposes_the_item13_capture_contract() -> None:
    makefile = (REPO / "Makefile").read_text(encoding="utf-8")
    recipe = re.search(
        r"^demo-verify-item13-evidence:.*?(?=^\S|\Z)", makefile, re.MULTILINE | re.DOTALL
    )
    assert recipe is not None
    for required in (
        "EVIDENCE_DIR",
        "ITEM13_HAR",
        "ITEM13_HEADERS_SCREENSHOT",
        "ITEM13_TIMING_SCREENSHOT",
        "CHROME_VERSION",
        "CAPTURED_AT",
        "CAPTURE_TIMEZONE",
        "CANDIDATE_SHA",
        "RUNTIME_URL",
        "--screenshots-reviewed-redacted",
    ):
        assert required in recipe.group(0)
    help_output = subprocess.run(
        ["make", "help"], cwd=REPO, check=True, capture_output=True, text=True
    ).stdout
    assert "demo-verify-item13-evidence" in help_output
    assert "demo-acceptance-3x" in help_output
