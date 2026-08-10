#!/usr/bin/env python3
"""Create or revalidate sanitized Chrome DevTools evidence for scored item 1.3."""

from __future__ import annotations

import argparse
import pathlib
import subprocess
import sys
from typing import Any, Callable


ROOT = pathlib.Path(__file__).resolve().parents[1]
EXPECTED_ORIGIN_HTTPS = "https://github.com/SubhajL/pwa-bigdata-demo.git"
EXPECTED_ORIGIN_SSH = "git@github.com:SubhajL/pwa-bigdata-demo.git"
sys.path.insert(0, str(ROOT / "scripts" / "lib"))

from item13_har_evidence import EvidenceError, verify_and_write, verify_manifest  # noqa: E402


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    capture = subparsers.add_parser("capture", help="sanitize and validate a raw Chrome HAR")
    capture.add_argument("--har", required=True, type=pathlib.Path)
    capture.add_argument("--evidence-dir", required=True, type=pathlib.Path)
    capture.add_argument("--headers-screenshot", required=True, type=pathlib.Path)
    capture.add_argument("--timing-screenshot", required=True, type=pathlib.Path)
    capture.add_argument("--chrome-version", required=True)
    capture.add_argument("--captured-at", required=True)
    capture.add_argument("--timezone", required=True)
    capture.add_argument("--sha", required=True)
    capture.add_argument("--runtime-url", required=True)
    capture.add_argument("--screenshots-reviewed-redacted", action="store_true")
    verify = subparsers.add_parser("verify", help="revalidate a finalized manifest and hashes")
    verify.add_argument("--manifest", required=True, type=pathlib.Path)
    verify.add_argument("--evidence-dir", required=True, type=pathlib.Path)
    verify.add_argument("--sha", required=True)
    verify.add_argument("--runtime-url", required=True)
    return parser


def _capture(
    args: argparse.Namespace, source_snapshotter: Callable[[], dict[str, Any]]
) -> pathlib.Path:
    return verify_and_write(
        raw_har=args.har,
        evidence_dir=args.evidence_dir,
        headers_screenshot=args.headers_screenshot,
        timing_screenshot=args.timing_screenshot,
        browser_name="Google Chrome",
        browser_version=args.chrome_version,
        captured_at=args.captured_at,
        timezone_name=args.timezone,
        sha=args.sha,
        runtime_url=args.runtime_url,
        candidate_root=ROOT,
        screenshots_reviewed_redacted=args.screenshots_reviewed_redacted,
        source_snapshotter=source_snapshotter,
    )


def _git(*arguments: str) -> str:
    try:
        result = subprocess.run(
            ["/usr/bin/git", "-C", str(ROOT), *arguments],
            env={"PATH": "/usr/bin:/bin"},
            capture_output=True,
            text=True,
            timeout=10,
        )
    except subprocess.TimeoutExpired as exc:
        raise EvidenceError("trusted Git source verification timed out") from exc
    if result.returncode != 0:
        detail = result.stderr.strip() or "Git command failed"
        raise EvidenceError(f"trusted Git source verification failed: {detail}")
    return result.stdout.strip()


def _source_snapshot(expected_sha: str) -> dict[str, object]:
    origin_url = _git("remote", "get-url", "origin")
    if origin_url not in {EXPECTED_ORIGIN_HTTPS, EXPECTED_ORIGIN_SSH}:
        raise EvidenceError(f"item 1.3 requires the canonical GitHub origin; got {origin_url!r}")
    _git("fetch", "--quiet", "origin", "main")
    sha = _git("rev-parse", "HEAD")
    origin_main = _git("rev-parse", "refs/remotes/origin/main")
    status = _git("status", "--porcelain", "--untracked-files=normal")
    branch = _git("rev-parse", "--abbrev-ref", "HEAD")
    if sha != expected_sha:
        raise EvidenceError("requested SHA does not match the current candidate HEAD")
    if sha != origin_main:
        raise EvidenceError("item 1.3 requires HEAD == freshly fetched origin/main")
    if status:
        raise EvidenceError("item 1.3 requires a clean candidate worktree")
    return {
        "sha": sha,
        "origin_main": origin_main,
        "origin_url": origin_url,
        "branch": branch,
        "clean": True,
        "git_command_resolved": "/usr/bin/git",
    }


def main() -> int:
    args = _parser().parse_args()
    try:
        def source_snapshotter() -> dict[str, object]:
            return _source_snapshot(args.sha)

        if args.command == "capture":
            manifest_path = _capture(args, source_snapshotter)
        else:
            source_before = source_snapshotter()
            verify_manifest(
                manifest_path=args.manifest,
                evidence_dir=args.evidence_dir,
                candidate_root=ROOT,
                expected_sha=args.sha,
                expected_runtime_url=args.runtime_url,
                expected_source_snapshot=source_before,
            )
            if source_snapshotter() != source_before:
                raise EvidenceError("candidate source changed during item 1.3 revalidation")
            manifest_path = args.manifest.resolve()
    except EvidenceError as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        return 2
    print(manifest_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
