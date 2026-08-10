"""Validate and minimize literal Chrome DevTools evidence for scored item 1.3."""

from __future__ import annotations

import hashlib
import json
import math
import pathlib
import re
import struct
import zlib
from datetime import UTC, datetime
from typing import Any, Callable
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


SCHEMA = "item-1.3-devtools/v1"
ENDPOINT = "/api/telemetry/P-2/latest"
REQUIRED_FIELDS = ("asset_id", "ts", "signal", "value", "run_id", "simulated")
MIN_SCREENSHOT = (1280, 720)


class EvidenceError(ValueError):
    """Raised when capture material cannot become certifiable evidence."""


def _absolute_resolved(path: pathlib.Path, label: str) -> pathlib.Path:
    if not path.is_absolute():
        raise EvidenceError(f"{label} must be absolute: {path}")
    return path.resolve(strict=False)


def _is_within(path: pathlib.Path, directory: pathlib.Path) -> bool:
    try:
        path.relative_to(directory)
    except ValueError:
        return False
    return True


def _validate_paths(
    raw_har: pathlib.Path,
    evidence_dir: pathlib.Path,
    screenshots: tuple[pathlib.Path, pathlib.Path],
    candidate_root: pathlib.Path,
) -> tuple[pathlib.Path, pathlib.Path, tuple[pathlib.Path, pathlib.Path]]:
    candidate = _absolute_resolved(candidate_root, "candidate root")
    evidence = _absolute_resolved(evidence_dir, "evidence directory")
    raw = _absolute_resolved(raw_har, "raw HAR")
    shots = tuple(_absolute_resolved(path, "screenshot") for path in screenshots)
    if _is_within(evidence, candidate):
        raise EvidenceError(f"evidence directory must resolve outside the candidate: {evidence}")
    if _is_within(raw, candidate):
        raise EvidenceError("raw HAR must resolve outside the candidate worktree")
    if _is_within(raw, evidence):
        raise EvidenceError("raw HAR must remain outside the sanitized evidence directory")
    if len(set(shots)) != 2:
        raise EvidenceError("Headers and Timing screenshots must be distinct files")
    if any(path.parent != evidence for path in shots):
        raise EvidenceError("screenshots must be direct children of the evidence directory")
    if not raw.is_file() or any(not path.is_file() for path in shots):
        raise EvidenceError("raw HAR and both screenshot files must exist")
    return raw, evidence, (shots[0], shots[1])


def _validate_capture_metadata(
    browser_name: str,
    browser_version: str,
    captured_at: str,
    timezone_name: str,
    sha: str,
    runtime_url: str,
) -> tuple[datetime, str]:
    if browser_name != "Google Chrome":
        raise EvidenceError("literal DevTools evidence requires Google Chrome")
    if not re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,3}", browser_version):
        raise EvidenceError("browser version must be a dotted numeric Google Chrome version")
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise EvidenceError("SHA must be the full 40-character lowercase Git commit")
    try:
        captured = datetime.fromisoformat(captured_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise EvidenceError("capture timestamp must be ISO-8601") from exc
    if captured.tzinfo is None or captured.utcoffset() is None:
        raise EvidenceError("capture timestamp must include a UTC offset")
    try:
        zone = ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError as exc:
        raise EvidenceError(f"capture timezone is unknown: {timezone_name}") from exc
    if captured.utcoffset() != captured.astimezone(zone).utcoffset():
        raise EvidenceError("capture timestamp UTC offset does not match the named timezone")
    return captured, _runtime_base(runtime_url)


def _runtime_base(runtime_url: str) -> str:
    parsed = urlsplit(runtime_url)
    if parsed.username or parsed.password:
        raise EvidenceError("runtime URL must not contain credentials")
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise EvidenceError("runtime URL must be an absolute HTTP(S) origin")
    if parsed.path not in {"", "/"} or parsed.query or parsed.fragment:
        raise EvidenceError("runtime URL must contain only the origin")
    return runtime_url.rstrip("/")


def _json_object(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise EvidenceError(f"{label} must be a JSON object")
    return value


def _headers(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        raise EvidenceError("HAR headers must be a list")
    return [_json_object(item, "HAR header") for item in value]


def _db_duration(response: dict[str, Any]) -> float:
    for header in _headers(response.get("headers")):
        if str(header.get("name", "")).lower() != "server-timing":
            continue
        match = re.search(
            r"(?:^|,)\s*db\s*;\s*dur\s*=\s*([0-9]+(?:\.[0-9]+)?)",
            str(header.get("value", "")),
        )
        if match:
            duration = float(match.group(1))
            if math.isfinite(duration) and duration >= 0:
                return duration
    raise EvidenceError("every response must contain finite Server-Timing: db;dur=…")


def _response_body(response: dict[str, Any]) -> tuple[dict[str, Any], int]:
    content = _json_object(response.get("content"), "HAR response content")
    if content.get("encoding"):
        raise EvidenceError("encoded HAR response content is not accepted")
    text = content.get("text")
    if not isinstance(text, str):
        raise EvidenceError("HAR with response content is required")
    try:
        body = _json_object(json.loads(text), "telemetry response")
    except json.JSONDecodeError as exc:
        raise EvidenceError("telemetry response content must be JSON") from exc
    missing = [field for field in REQUIRED_FIELDS if field not in body]
    if missing:
        raise EvidenceError(f"telemetry response is missing fields: {', '.join(missing)}")
    if body["asset_id"] != "P-2":
        raise EvidenceError("telemetry response asset_id must be P-2")
    if body["simulated"] is not True:
        raise EvidenceError("telemetry response simulated must be true")
    value = body["value"]
    if isinstance(value, bool) or not isinstance(value, int | float) or not math.isfinite(value):
        raise EvidenceError("telemetry response value must be finite and numeric")
    for field in ("ts", "signal", "run_id"):
        if not isinstance(body[field], str) or not body[field]:
            raise EvidenceError(f"telemetry response {field} must be a non-empty string")
    sanitized = {field: body[field] for field in REQUIRED_FIELDS}
    return sanitized, len(body) - len(sanitized)


def _finite_elapsed(entry: dict[str, Any]) -> float:
    elapsed = entry.get("time")
    if isinstance(elapsed, bool) or not isinstance(elapsed, int | float):
        raise EvidenceError("HAR entry time must be numeric")
    value = float(elapsed)
    if not math.isfinite(value) or value < 0:
        raise EvidenceError("HAR entry time must be finite and non-negative")
    return value


def _sanitize_entry(entry: dict[str, Any], target: str) -> tuple[dict[str, Any], float, float, int]:
    request = _json_object(entry.get("request"), "HAR request")
    response = _json_object(entry.get("response"), "HAR response")
    if request.get("method") != "GET":
        raise EvidenceError("every exact endpoint entry must use GET")
    if response.get("status") != 200:
        raise EvidenceError("every exact endpoint entry must have HTTP 200")
    elapsed = _finite_elapsed(entry)
    db_duration = _db_duration(response)
    body, removed_body_fields = _response_body(response)
    removed = len(_headers(request.get("headers"))) + len(_headers(response.get("headers"))) - 1
    sanitized = {
        "startedDateTime": entry.get("startedDateTime"),
        "time": elapsed,
        "request": {"method": "GET", "url": target, "headers": []},
        "response": {
            "status": 200,
            "headers": [{"name": "Server-Timing", "value": f"db;dur={db_duration:g}"}],
            "content": {
                "mimeType": "application/json",
                "text": json.dumps(body, sort_keys=True, separators=(",", ":")),
            },
        },
    }
    return sanitized, elapsed, db_duration, max(removed, 0) + 2 + removed_body_fields


def _sanitize_har(
    raw: pathlib.Path, target: str
) -> tuple[dict[str, Any], list[float], list[float], int]:
    try:
        document = _json_object(json.loads(raw.read_text(encoding="utf-8")), "HAR")
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise EvidenceError("raw HAR must be readable UTF-8 JSON") from exc
    log = _json_object(document.get("log"), "HAR log")
    entries = log.get("entries")
    if not isinstance(entries, list):
        raise EvidenceError("HAR log entries must be a list")
    selected = [
        _json_object(entry, "HAR entry")
        for entry in entries
        if isinstance(entry, dict)
        and isinstance(entry.get("request"), dict)
        and entry["request"].get("url") == target
    ]
    if len(selected) < 5:
        raise EvidenceError("at least five exact endpoint HAR entries are required")
    sanitized_entries: list[dict[str, Any]] = []
    elapsed_values: list[float] = []
    db_values: list[float] = []
    removed = 0
    for entry in selected:
        clean, elapsed, db_duration, entry_removed = _sanitize_entry(entry, target)
        sanitized_entries.append(clean)
        elapsed_values.append(elapsed)
        db_values.append(db_duration)
        removed += entry_removed
    return (
        {
            "log": {
                "version": "1.2",
                "creator": {"name": "item-1.3 verifier", "version": "1"},
                "entries": sanitized_entries,
            }
        },
        elapsed_values,
        db_values,
        removed,
    )


def _png_dimensions(path: pathlib.Path) -> tuple[int, int]:
    data = path.read_bytes()
    if len(data) < 45 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise EvidenceError(f"DevTools screenshot must be a valid PNG: {path.name}")
    position = 8
    width = height = 0
    found_idat = found_iend = False
    while position + 12 <= len(data):
        length = struct.unpack(">I", data[position : position + 4])[0]
        end = position + 12 + length
        if end > len(data):
            raise EvidenceError(f"DevTools screenshot must be a valid PNG: {path.name}")
        kind = data[position + 4 : position + 8]
        payload = data[position + 8 : position + 8 + length]
        actual_crc = struct.unpack(">I", data[end - 4 : end])[0]
        if zlib.crc32(kind + payload) & 0xFFFFFFFF != actual_crc:
            raise EvidenceError(f"DevTools screenshot must be a valid PNG: {path.name}")
        if kind == b"IHDR" and position == 8 and length == 13:
            width, height = struct.unpack(">II", payload[:8])
        elif kind == b"IDAT":
            found_idat = True
        elif kind == b"IEND" and length == 0:
            found_iend = end == len(data)
            break
        position = end
    if not width or not height or not found_idat or not found_iend:
        raise EvidenceError(f"DevTools screenshot must be a valid PNG: {path.name}")
    if width < MIN_SCREENSHOT[0] or height < MIN_SCREENSHOT[1]:
        raise EvidenceError(
            f"DevTools screenshot must be at least 1280x720: {path.name} is {width}x{height}"
        )
    return width, height


def _sha256(path: pathlib.Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _artifact_name(captured: datetime, sha: str, suffix: str) -> str:
    stamp = captured.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
    return f"item13-{stamp}-{sha[:12]}-{suffix}"


def _screenshot_records(
    shots: tuple[pathlib.Path, pathlib.Path],
) -> list[dict[str, Any]]:
    dimensions = [_png_dimensions(path) for path in shots]
    return [
        {
            "surface": surface,
            "filename": path.name,
            "sha256": _sha256(path),
            "width": size[0],
            "height": size[1],
            "visually_reviewed_redacted": True,
        }
        for surface, path, size in zip(("headers", "timing"), shots, dimensions, strict=True)
    ]


def _artifact_path(evidence: pathlib.Path, record: dict[str, Any], label: str) -> pathlib.Path:
    filename = record.get("filename")
    if not isinstance(filename, str) or pathlib.Path(filename).name != filename:
        raise EvidenceError(f"{label} filename must be a plain basename")
    path = evidence / filename
    try:
        resolved = path.resolve(strict=True)
    except OSError as exc:
        raise EvidenceError(f"{label} file is missing: {filename}") from exc
    if path.is_symlink() or resolved.parent != evidence or not resolved.is_file():
        raise EvidenceError(f"{label} must be a regular file inside the evidence directory")
    if not path.is_file():
        raise EvidenceError(f"{label} file is missing: {filename}")
    expected_hash = record.get("sha256")
    if not isinstance(expected_hash, str) or _sha256(path) != expected_hash:
        raise EvidenceError(f"{label} hash mismatch: {filename}")
    return path


def _verify_screenshots(evidence: pathlib.Path, value: Any) -> None:
    if not isinstance(value, list) or len(value) != 2:
        raise EvidenceError("manifest must contain separate Headers and Timing screenshots")
    records = [_json_object(item, "screenshot artifact") for item in value]
    if {record.get("surface") for record in records} != {"headers", "timing"}:
        raise EvidenceError("screenshot surfaces must be exactly headers and timing")
    for record in records:
        if record.get("visually_reviewed_redacted") is not True:
            raise EvidenceError("every screenshot must be visually reviewed and redacted")
        path = _artifact_path(evidence, record, "screenshot")
        width, height = _png_dimensions(path)
        if record.get("width") != width or record.get("height") != height:
            raise EvidenceError(f"screenshot dimensions mismatch: {path.name}")


def _verify_check_contract(checks: dict[str, Any], elapsed: list[float]) -> None:
    expected = {
        "method": "GET",
        "statuses": [200] * len(elapsed),
        "budget_ms": 500,
        "response_fields": list(REQUIRED_FIELDS),
    }
    if any(checks.get(key) != value for key, value in expected.items()):
        raise EvidenceError("manifest contract fields do not match item 1.3")
    if sum(elapsed) / len(elapsed) > 500:
        raise EvidenceError("manifest contract exceeds the 500 ms mean budget")


def _verify_source_contract(
    value: Any, expected_sha: str, expected_current: dict[str, Any] | None
) -> None:
    source = _json_object(value, "manifest source")
    before = _json_object(source.get("before"), "manifest source before")
    after = _json_object(source.get("after"), "manifest source after")
    required = {"sha", "origin_main", "origin_url", "branch", "clean", "git_command_resolved"}
    if set(before) != required or set(after) != required:
        raise EvidenceError("manifest source snapshots have the wrong fields")
    for snapshot in (before, after):
        if snapshot["sha"] != expected_sha or snapshot["origin_main"] != expected_sha:
            raise EvidenceError("manifest source snapshot is not exact origin/main")
        if snapshot["clean"] is not True or snapshot["git_command_resolved"] != "/usr/bin/git":
            raise EvidenceError("manifest source snapshot is not clean or trusted")
    if before != after:
        raise EvidenceError("manifest source changed during capture")
    if expected_current is not None and before != expected_current:
        raise EvidenceError("manifest source does not match current canonical source")


def _verify_sanitized_har(
    evidence: pathlib.Path,
    manifest: dict[str, Any],
    runtime_base: str,
) -> None:
    artifacts = _json_object(manifest.get("artifacts"), "manifest artifacts")
    record = _json_object(artifacts.get("sanitized_har"), "sanitized HAR artifact")
    path = _artifact_path(evidence, record, "sanitized HAR")
    normalized, elapsed, db_values, _ = _sanitize_har(path, runtime_base + ENDPOINT)
    try:
        current = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise EvidenceError("sanitized HAR must be readable UTF-8 JSON") from exc
    if current != normalized:
        raise EvidenceError("artifact is not the minimal sanitized HAR")
    checks = _json_object(manifest.get("checks"), "manifest checks")
    _verify_check_contract(checks, elapsed)
    expected_mean = round(sum(elapsed) / len(elapsed), 3)
    if checks.get("entry_count") != len(elapsed) or checks.get("mean_ms") != expected_mean:
        raise EvidenceError("manifest HAR count or mean does not match the sanitized HAR")
    if checks.get("round_trip_ms") != elapsed or checks.get("server_timing_db_ms") != db_values:
        raise EvidenceError("manifest HAR timings do not match the sanitized HAR")
    _verify_screenshots(evidence, artifacts.get("screenshots"))


def verify_manifest(
    *,
    manifest_path: pathlib.Path,
    evidence_dir: pathlib.Path,
    candidate_root: pathlib.Path,
    expected_sha: str,
    expected_runtime_url: str,
    expected_source_snapshot: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Revalidate a finalized manifest and every referenced artifact hash."""
    evidence = _absolute_resolved(evidence_dir, "evidence directory")
    candidate = _absolute_resolved(candidate_root, "candidate root")
    manifest_file = _absolute_resolved(manifest_path, "manifest")
    if _is_within(evidence, candidate):
        raise EvidenceError("evidence directory must resolve outside the candidate")
    if manifest_file.parent != evidence or not manifest_file.is_file():
        raise EvidenceError("manifest must be a direct child of the evidence directory")
    try:
        manifest = _json_object(json.loads(manifest_file.read_text(encoding="utf-8")), "manifest")
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise EvidenceError("manifest must be readable UTF-8 JSON") from exc
    if manifest.get("schema") != SCHEMA or manifest.get("result") != "passed":
        raise EvidenceError("manifest is not passed item-1.3-devtools/v1 evidence")
    _verify_source_contract(manifest.get("source"), expected_sha, expected_source_snapshot)
    browser = _json_object(manifest.get("browser"), "manifest browser")
    capture = _json_object(manifest.get("capture"), "manifest capture")
    if capture.get("endpoint") != ENDPOINT:
        raise EvidenceError("manifest contract endpoint does not match item 1.3")
    _, runtime_base = _validate_capture_metadata(
        str(browser.get("name", "")),
        str(browser.get("version", "")),
        str(capture.get("captured_at", "")),
        str(capture.get("timezone", "")),
        expected_sha,
        str(capture.get("runtime_url", "")),
    )
    if runtime_base != _runtime_base(expected_runtime_url):
        raise EvidenceError("manifest runtime URL does not match the expected runtime")
    _verify_sanitized_har(evidence, manifest, runtime_base)
    return manifest


def _manifest(
    *,
    sha: str,
    browser_name: str,
    browser_version: str,
    captured_at: str,
    timezone_name: str,
    runtime_base: str,
    elapsed: list[float],
    db_values: list[float],
    removed: int,
    sanitized_name: str,
    sanitized_hash: str,
    screenshot_records: list[dict[str, Any]],
    source_before: dict[str, Any],
    source_after: dict[str, Any],
) -> dict[str, Any]:
    return {
        "schema": SCHEMA,
        "result": "passed",
        "source": {"before": source_before, "after": source_after},
        "browser": {"name": browser_name, "version": browser_version},
        "capture": {
            "captured_at": captured_at,
            "timezone": timezone_name,
            "runtime_url": runtime_base,
            "endpoint": ENDPOINT,
        },
        "checks": {
            "entry_count": len(elapsed),
            "method": "GET",
            "statuses": [200] * len(elapsed),
            "round_trip_ms": elapsed,
            "mean_ms": round(sum(elapsed) / len(elapsed), 3),
            "budget_ms": 500,
            "server_timing_db_ms": db_values,
            "response_fields": list(REQUIRED_FIELDS),
        },
        "sanitization": {
            "removed_fields_and_headers": removed,
            "raw_har_in_evidence_directory": False,
        },
        "artifacts": {
            "sanitized_har": {"filename": sanitized_name, "sha256": sanitized_hash},
            "screenshots": screenshot_records,
        },
    }


def _write_outputs(
    sanitized_path: pathlib.Path,
    manifest_path: pathlib.Path,
    sanitized_bytes: bytes,
    manifest: dict[str, Any],
) -> None:
    if sanitized_path.exists() or manifest_path.exists():
        raise EvidenceError("verified output already exists; refusing to clobber evidence")
    try:
        with sanitized_path.open("xb") as handle:
            handle.write(sanitized_bytes)
        with manifest_path.open("x", encoding="utf-8") as handle:
            json.dump(manifest, handle, indent=2, sort_keys=True)
            handle.write("\n")
    except FileExistsError as exc:
        raise EvidenceError("verified output already exists; refusing to clobber evidence") from exc


def _prepare_outputs(
    *,
    raw: pathlib.Path,
    evidence: pathlib.Path,
    shots: tuple[pathlib.Path, pathlib.Path],
    captured: datetime,
    captured_at: str,
    timezone_name: str,
    browser_name: str,
    browser_version: str,
    sha: str,
    runtime_base: str,
    source_snapshotter: Callable[[], dict[str, Any]],
) -> tuple[pathlib.Path, pathlib.Path, bytes, dict[str, Any]]:
    source_before = source_snapshotter()
    sanitized, elapsed, db_values, removed = _sanitize_har(raw, runtime_base + ENDPOINT)
    mean_ms = sum(elapsed) / len(elapsed)
    if mean_ms > 500:
        raise EvidenceError(f"browser round-trip mean {mean_ms:.3f} ms exceeds 500 ms")
    sanitized_name = _artifact_name(captured, sha, "sanitized.har")
    manifest_name = _artifact_name(captured, sha, "manifest.json")
    sanitized_path, manifest_path = evidence / sanitized_name, evidence / manifest_name
    sanitized_bytes = (json.dumps(sanitized, indent=2, sort_keys=True) + "\n").encode()
    source_after = source_snapshotter()
    manifest = _manifest(
        sha=sha,
        browser_name=browser_name,
        browser_version=browser_version,
        captured_at=captured_at,
        timezone_name=timezone_name,
        runtime_base=runtime_base,
        elapsed=elapsed,
        db_values=db_values,
        removed=removed,
        sanitized_name=sanitized_name,
        sanitized_hash=hashlib.sha256(sanitized_bytes).hexdigest(),
        screenshot_records=_screenshot_records(shots),
        source_before=source_before,
        source_after=source_after,
    )
    return sanitized_path, manifest_path, sanitized_bytes, manifest


def verify_and_write(
    *,
    raw_har: pathlib.Path,
    evidence_dir: pathlib.Path,
    headers_screenshot: pathlib.Path,
    timing_screenshot: pathlib.Path,
    browser_name: str,
    browser_version: str,
    captured_at: str,
    timezone_name: str,
    sha: str,
    runtime_url: str,
    candidate_root: pathlib.Path,
    screenshots_reviewed_redacted: bool,
    source_snapshotter: Callable[[], dict[str, Any]],
) -> pathlib.Path:
    """Validate capture inputs and write sanitized HAR plus a hash-bound manifest."""
    raw, evidence, shots = _validate_paths(
        raw_har, evidence_dir, (headers_screenshot, timing_screenshot), candidate_root
    )
    captured, runtime_base = _validate_capture_metadata(
        browser_name, browser_version, captured_at, timezone_name, sha, runtime_url
    )
    if not screenshots_reviewed_redacted:
        raise EvidenceError("screenshots must be visually reviewed and redacted before hashing")
    sanitized_path, manifest_path, sanitized_bytes, manifest = _prepare_outputs(
        raw=raw,
        evidence=evidence,
        shots=shots,
        captured=captured,
        captured_at=captured_at,
        timezone_name=timezone_name,
        browser_name=browser_name,
        browser_version=browser_version,
        sha=sha,
        runtime_base=runtime_base,
        source_snapshotter=source_snapshotter,
    )
    evidence.mkdir(parents=True, exist_ok=True)
    _write_outputs(sanitized_path, manifest_path, sanitized_bytes, manifest)
    try:
        verify_manifest(
            manifest_path=manifest_path,
            evidence_dir=evidence,
            candidate_root=candidate_root,
            expected_sha=sha,
            expected_runtime_url=runtime_base,
            expected_source_snapshot=source_snapshotter(),
        )
    except EvidenceError:
        # A failed final source/hash check must not leave a passed-looking evidence bundle. These
        # are the two exclusive-create outputs from this invocation; operator-supplied screenshots
        # and the raw HAR remain untouched.
        sanitized_path.unlink(missing_ok=True)
        manifest_path.unlink(missing_ok=True)
        raise
    return manifest_path
