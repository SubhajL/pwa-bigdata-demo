"""Behavioral contract for the item-1.5 operator script."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "demo-scenario.sh"
COMPOSE = REPO / "infra" / "docker-compose.yml"

_FAKE_DOCKER = """#!/usr/bin/env bash
set -eu
printf '%s\\n' "$*" >> "$MOCK_DOCKER_LOG"
if [ "${1:-}" = "compose" ] && [[ "$*" == *" ps -q simulator" ]]; then
  printf '%s\\n' "${MOCK_SIM_ID:-}"
elif [ "${1:-}" = "inspect" ] && [[ "$*" == *State.Running* ]]; then
  printf '%s\\n' "${MOCK_SIM_RUNNING:-false}"
elif [ "${1:-}" = "inspect" ]; then
  printf 'FAULT_MODE=%s\\n' "${MOCK_SIM_MODE:-normal}"
elif [ "${1:-}" = "compose" ] && [[ "$*" == *" run --rm --no-deps "* ]]; then
  printf '{"published":1}\\n'
else
  printf 'unexpected docker arguments: %s\\n' "$*" >&2
  exit 70
fi
"""


def _run_script(
    tmp_path: Path, *, simulator_id: str, running: str = "true", mode: str = "normal"
) -> tuple[subprocess.CompletedProcess[str], str]:
    fake_bin = tmp_path / "bin"
    fake_bin.mkdir()
    docker = fake_bin / "docker"
    docker.write_text(_FAKE_DOCKER)
    docker.chmod(0o755)
    call_log = tmp_path / "docker-calls.log"
    env = {
        **os.environ,
        "PATH": f"{fake_bin}:{os.environ['PATH']}",
        "COMPOSE_FILE_PATH": str(COMPOSE),
        "COMPOSE_PROJECT_NAME": "item15-script-test",
        "RUN_ID": "script-test-run",
        "MOCK_DOCKER_LOG": str(call_log),
        "MOCK_SIM_ID": simulator_id,
        "MOCK_SIM_RUNNING": running,
        "MOCK_SIM_MODE": mode,
    }
    result = subprocess.run(
        [str(SCRIPT), "bad_asset"], capture_output=True, text=True, env=env, timeout=10
    )
    return result, call_log.read_text()


@pytest.mark.parametrize(
    ("simulator_id", "running", "mode", "reason"),
    [
        ("", "false", "normal", "requires the normal simulator service"),
        ("sim-1", "false", "normal", "requires the normal simulator service"),
        ("sim-1", "true", "anomaly", "requires FAULT_MODE=normal"),
    ],
)
def test_bad_asset_refuses_without_a_running_normal_simulator(
    tmp_path: Path, simulator_id: str, running: str, mode: str, reason: str
) -> None:
    result, calls = _run_script(
        tmp_path, simulator_id=simulator_id, running=running, mode=mode
    )

    assert result.returncode == 1
    assert reason in result.stderr
    assert " run --rm --no-deps " not in calls


def test_bad_asset_runs_one_short_lived_publisher_beside_normal(tmp_path: Path) -> None:
    result, calls = _run_script(tmp_path, simulator_id="sim-1")

    assert result.returncode == 0, result.stderr
    assert "compose --file" in calls
    assert "ps -q simulator" in calls
    assert " run --rm --no-deps " in calls
    assert "-e RUN_ID=script-test-run" in calls
    assert "python -m app.inject_bad_asset" in calls
    assert "one bad envelope PUBACKed" in result.stdout
