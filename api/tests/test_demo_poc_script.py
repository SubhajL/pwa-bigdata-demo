"""Behavioral contract for the one-command POC readiness wrapper."""

from __future__ import annotations

import os
import pathlib
import shutil
import stat
import subprocess
import textwrap

import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "demo-poc.sh"
SCENARIO = REPO / "scripts" / "demo-scenario.sh"
MAKEFILE = REPO / "Makefile"
RUNBOOK = REPO / "docs" / "demo-runbook.md"


def _executable(path: pathlib.Path, source: str) -> None:
    path.write_text(textwrap.dedent(source).lstrip(), encoding="utf-8")
    path.chmod(path.stat().st_mode | stat.S_IEXEC)


def _sandbox(tmp_path: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path, pathlib.Path]:
    root = tmp_path / "candidate"
    scripts = root / "scripts"
    fake_bin = tmp_path / "bin"
    scripts.mkdir(parents=True)
    fake_bin.mkdir()
    shutil.copy2(SCRIPT, scripts / SCRIPT.name)

    _executable(
        scripts / "demo-preflight.sh",
        """
        #!/usr/bin/env bash
        set -euo pipefail
        : > "$PREFLIGHT_MARKER"
        exit "${PREFLIGHT_EXIT:-0}"
        """,
    )
    _executable(
        scripts / "demo-scenario.sh",
        """
        #!/usr/bin/env bash
        set -euo pipefail
        test "${1:-}" = normal
        test "${DEMO_SCENARIO_REQUIRE_DIRECTOR_RESET:-}" = 1
        case "${DEMO_SCENARIO_SIMULATOR_RUN_ID:-}" in poc-ready-*) ;; *) exit 9 ;; esac
        : > "$SCENARIO_MARKER"
        printf '%s\n' 'DEMO_DIRECTOR_RESET_RUN_ID=demo-normal-1'
        exit "${SCENARIO_EXIT:-0}"
        """,
    )
    _executable(
        fake_bin / "curl",
        """
        #!/usr/bin/env bash
        set -euo pipefail
        url="${*: -1}"
        case "$url" in
          */api/pipeline/status?mqtt_run_id=*)
            run_id="${url##*mqtt_run_id=}"
            printf '{"state":"%s","mqtt_run":{"run_id":"%s","telemetry":%s}}\n' \
              "${PIPELINE_STATE:-connected}" "$run_id" \
              "${MQTT_RUN_TELEMETRY:-1}"
            ;;
          */api/demo/scenario)
            run_id="${DEMO_RUN_ID:-demo-normal-1}"
            printf '{"enabled":%s,"active_run_id":"%s"}\n' \
              "${DEMO_ENABLED:-true}" "$run_id"
            ;;
          */api/health/P-2)
            printf '{"status":"%s"}\n' "${HEALTH_STATUS:-normal}"
            ;;
          *) exit 22 ;;
        esac
        """,
    )
    return root, tmp_path / "preflight-called", tmp_path / "scenario-called"


def _run(
    root: pathlib.Path,
    preflight_marker: pathlib.Path,
    scenario_marker: pathlib.Path,
    **extra_env: str,
) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ)
    env.update(
        {
            "PATH": f"{root.parent / 'bin'}{os.pathsep}{env['PATH']}",
            "PREFLIGHT_MARKER": str(preflight_marker),
            "SCENARIO_MARKER": str(scenario_marker),
            "DEMO_POC_READY_TIMEOUT_S": "1",
        }
    )
    env.update(extra_env)
    return subprocess.run(
        ["bash", str(root / "scripts" / "demo-poc.sh")],
        cwd=root,
        env=env,
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )


def _run_real_scenario(
    tmp_path: pathlib.Path, *, response: str, curl_exit: int = 0
) -> subprocess.CompletedProcess[str]:
    fake_bin = tmp_path / "real-scenario-bin"
    fake_bin.mkdir()
    _executable(fake_bin / "docker", "#!/bin/sh\nexit 0\n")
    _executable(
        fake_bin / "curl",
        '#!/bin/sh\nprintf \'%s\\n\' "$DIRECTOR_RESPONSE"\nexit "$CURL_EXIT"\n',
    )
    env = dict(os.environ)
    env.update(
        {
            "PATH": f"{fake_bin}{os.pathsep}{env['PATH']}",
            "DEMO_SCENARIO_REQUIRE_DIRECTOR_RESET": "1",
            "DEMO_SCENARIO_SIMULATOR_RUN_ID": "poc-ready-test-run",
            "DIRECTOR_RESPONSE": response,
            "CURL_EXIT": str(curl_exit),
        }
    )
    return subprocess.run(
        ["bash", str(SCENARIO), "normal"],
        cwd=REPO,
        env=env,
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )


def test_combined_poc_command_is_wired_and_replaces_step_0b() -> None:
    assert SCRIPT.is_file(), "scripts/demo-poc.sh must provide the combined POC command"
    makefile = MAKEFILE.read_text(encoding="utf-8")
    assert "demo-poc:" in makefile
    assert "scripts/demo-poc.sh" in makefile
    runbook = RUNBOOK.read_text(encoding="utf-8")
    assert "make demo-poc" in runbook
    assert "## 0b." not in runbook
    assert "§0b" not in runbook


def test_success_requires_preflight_normal_director_and_fresh_committed_traffic(
    tmp_path: pathlib.Path,
) -> None:
    root, preflight, scenario = _sandbox(tmp_path)

    result = _run(root, preflight, scenario)

    assert result.returncode == 0, result.stdout + result.stderr
    assert preflight.is_file()
    assert scenario.is_file()
    assert "✓ POC READY" in result.stdout
    assert "demo-normal-1" in result.stdout
    assert "poc-ready-" in result.stdout
    assert "committed telemetry: 1" in result.stdout


def test_preflight_or_director_failure_never_prints_ready(tmp_path: pathlib.Path) -> None:
    root, preflight, scenario = _sandbox(tmp_path)

    preflight_failure = _run(root, preflight, scenario, PREFLIGHT_EXIT="7")
    assert preflight_failure.returncode != 0
    assert preflight.is_file()
    assert not scenario.exists()
    assert "POC READY" not in preflight_failure.stdout

    preflight.unlink()
    director_failure = _run(root, preflight, scenario, SCENARIO_EXIT="8")
    assert director_failure.returncode != 0
    assert scenario.is_file()
    assert "POC READY" not in director_failure.stdout


def test_stale_health_or_no_new_commit_times_out_fail_closed(tmp_path: pathlib.Path) -> None:
    root, preflight, scenario = _sandbox(tmp_path)

    unhealthy = _run(root, preflight, scenario, HEALTH_STATUS="critical")
    assert unhealthy.returncode != 0
    assert "normal baseline was not observable" in unhealthy.stderr
    assert "POC READY" not in unhealthy.stdout

    no_growth = _run(root, preflight, scenario, MQTT_RUN_TELEMETRY="0")
    assert no_growth.returncode != 0
    assert "normal baseline was not observable" in no_growth.stderr
    assert "POC READY" not in no_growth.stdout


def test_unscoped_or_queued_traffic_cannot_forge_the_fresh_simulator_run(
    tmp_path: pathlib.Path,
) -> None:
    root, preflight, scenario = _sandbox(tmp_path)

    result = _run(root, preflight, scenario, MQTT_RUN_TELEMETRY="0")

    assert result.returncode != 0
    assert "fresh MQTT run" in result.stderr
    assert "POC READY" not in result.stdout


def test_active_director_run_must_match_the_normal_reset_response(tmp_path: pathlib.Path) -> None:
    root, preflight, scenario = _sandbox(tmp_path)

    result = _run(root, preflight, scenario, DEMO_RUN_ID="concurrent-pressure-drop")

    assert result.returncode != 0
    assert "want demo-normal-1" in result.stderr
    assert "POC READY" not in result.stdout


def test_timeout_reports_the_last_safe_probe_state(tmp_path: pathlib.Path) -> None:
    root, preflight, scenario = _sandbox(tmp_path)

    result = _run(root, preflight, scenario, DEMO_ENABLED="false")

    assert result.returncode != 0
    assert "director enabled=False" in result.stderr


def test_poc_strict_mode_turns_a_failed_director_reset_into_an_error(
    tmp_path: pathlib.Path,
) -> None:
    result = _run_real_scenario(tmp_path, response="", curl_exit=22)

    assert result.returncode != 0
    assert "refusing to claim a POC-ready baseline" in result.stderr


def test_real_scenario_strict_mode_emits_one_validated_normal_run_token(
    tmp_path: pathlib.Path,
) -> None:
    response = (
        '{"run_id":"demo-normal-real","mode":"normal","target":"P-2",'
        '"injected_readings":121,"dead_letters":0,"removed_rows":0,"simulated":true}'
    )

    result = _run_real_scenario(tmp_path, response=response)

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.count("DEMO_DIRECTOR_RESET_RUN_ID=demo-normal-real") == 1


@pytest.mark.parametrize(
    "response",
    (
        "not-json",
        '{"run_id":"wrong-mode","mode":"pressure_drop","target":"P-2"}',
        '{"mode":"normal","target":"P-2"}',
    ),
)
def test_real_scenario_strict_mode_rejects_invalid_success_bodies(
    tmp_path: pathlib.Path, response: str
) -> None:
    result = _run_real_scenario(tmp_path, response=response)

    assert result.returncode != 0
    assert "invalid normal/P-2 response" in result.stderr
