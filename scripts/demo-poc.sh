#!/usr/bin/env bash
# One command that combines stack readiness with the former Step 0b demo-director baseline.
# This is deliberately warm and non-destructive: it never removes Docker volumes or triggers a
# scored fault. It exits only after the normal P-2 baseline and committed telemetry from a freshly
# assigned MQTT producer run are observable, so "POC READY" is a runtime predicate.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
API="${API_BASE:-http://localhost:8000}"
WEB="${WEB_BASE:-http://localhost:5173}"
READY_TIMEOUT_S="${DEMO_POC_READY_TIMEOUT_S:-45}"
CURL=(curl -sf --connect-timeout 2 --max-time 5)

case "$READY_TIMEOUT_S" in
  '' | *[!0-9]*)
    echo "REFUSED: DEMO_POC_READY_TIMEOUT_S must be an integer from 1 to 300" >&2
    exit 2
    ;;
esac
if [ "$READY_TIMEOUT_S" -lt 1 ] || [ "$READY_TIMEOUT_S" -gt 300 ]; then
  echo "REFUSED: DEMO_POC_READY_TIMEOUT_S must be an integer from 1 to 300" >&2
  exit 2
fi

echo "═══ PWA big-data demo — one-command POC readiness ═══"
"$ROOT/scripts/demo-preflight.sh"

echo "→ establishing the deterministic P-2 normal baseline …"
simulator_run_id="poc-ready-$(date -u +%Y%m%dT%H%M%SZ)-$$"
scenario_output=""
if ! scenario_output=$(DEMO_SCENARIO_REQUIRE_DIRECTOR_RESET=1 \
  DEMO_SCENARIO_SIMULATOR_RUN_ID="$simulator_run_id" \
  "$ROOT/scripts/demo-scenario.sh" normal); then
  printf '%s\n' "$scenario_output"
  exit 1
fi
printf '%s\n' "$scenario_output"
normal_run_id=$(printf '%s\n' "$scenario_output" \
  | sed -n 's/^DEMO_DIRECTOR_RESET_RUN_ID=//p' | tail -n 1)
if [ -z "$normal_run_id" ]; then
  echo "✗ normal reset did not return a traceable director run_id" >&2
  exit 1
fi

deadline=$(( $(date +%s) + READY_TIMEOUT_S ))
last_reason="no readiness probe completed"
while [ "$(date +%s)" -lt "$deadline" ]; do
  demo_body=""
  health_body=""
  pipeline_body=""
  if ! demo_body=$("${CURL[@]}" "$API/api/demo/scenario" 2>/dev/null); then
    last_reason="director status route unreachable"
    sleep 1
    continue
  fi
  if ! health_body=$("${CURL[@]}" "$API/api/health/P-2" 2>/dev/null); then
    last_reason="P-2 health route unreachable"
    sleep 1
    continue
  fi
  if ! pipeline_body=$("${CURL[@]}" \
    "$API/api/pipeline/status?mqtt_run_id=$simulator_run_id" 2>/dev/null); then
    last_reason="pipeline status route unreachable"
    sleep 1
    continue
  fi
  if probe=$(python3 - "$normal_run_id" "$simulator_run_id" "$demo_body" "$health_body" \
    "$pipeline_body" <<'PY'
import json
import sys

expected_run = sys.argv[1]
expected_mqtt_run = sys.argv[2]
demo = json.loads(sys.argv[3])
health = json.loads(sys.argv[4])
pipeline = json.loads(sys.argv[5])
mqtt_run = pipeline.get("mqtt_run") or {}
committed = mqtt_run.get("telemetry")
run_id = demo.get("active_run_id")
ready = (
    demo.get("enabled") is True
    and run_id == expected_run
    and health.get("status") == "normal"
    and pipeline.get("state") == "connected"
    and mqtt_run.get("run_id") == expected_mqtt_run
    and isinstance(committed, int)
    and not isinstance(committed, bool)
    and committed > 0
)
if not ready:
    print(
        f"director enabled={demo.get('enabled')} run={run_id or '<none>'} "
        f"(want {expected_run}); P-2 health={health.get('status')}; "
        f"pipeline state={pipeline.get('state')}; "
        f"fresh MQTT run={mqtt_run.get('run_id') or '<none>'} "
        f"(want {expected_mqtt_run}) committed={committed}>0"
    )
    raise SystemExit(0)
print(f"READY|{run_id}|{committed}")
PY
  ); then
    if [[ "$probe" = READY\|* ]]; then
      summary="${probe#READY|}"
      run_id="${summary%%|*}"
      committed="${summary##*|}"
      echo "────────────────────────────────────────"
      echo "✓ POC READY — preflight green, P-2 normal, director live, MQTT commits resumed."
      echo "  director run_id: $run_id"
      echo "  fresh MQTT simulator run_id: $simulator_run_id"
      echo "  committed telemetry: $committed"
      echo "  frontend: $WEB"
      echo "  pipeline: $WEB/pipeline"
      echo "  twin + scenario controls: $WEB/operations"
      echo "  predictive: $WEB/predictive"
      echo "  Swagger: $API/docs"
      echo "  Start the scored arc from /operations; no fault was triggered automatically."
      exit 0
    fi
    last_reason="$probe"
  else
    last_reason="one or more readiness routes returned malformed JSON"
  fi
  sleep 1
done

echo "✗ POC NOT READY — the normal baseline was not observable within ${READY_TIMEOUT_S}s" >&2
echo "  require: exact normal director run, P-2 normal, pipeline connected," >&2
echo "           fresh MQTT run $simulator_run_id committed > 0" >&2
echo "  last observed: $last_reason" >&2
exit 1
