#!/usr/bin/env bash
# Switch the telemetry simulator's fault mode for a scored-demo scenario (PR-17 / slice S-D).
#
# Continuous signal modes recreate just the `simulator` service because it reads FAULT_MODE
# at container start. `bad_asset` is different: it launches one short-lived publisher beside
# the untouched normal service. (`normal` also POSTs a best-effort director reset below.)
#   normal        — healthy telemetry (reset)
#   anomaly       — pump anomaly (item 2.3: symbol turns critical, SEC tooltip)
#   pressure_drop — pressure below band on a pump (item 2.4: pipe highlight + affected customers)
#   bad_asset     — publish exactly one unknown Asset ID beside normal traffic (item 1.5)
#
# Usage: scripts/demo-scenario.sh <mode>    (scripts/demo-scenario.sh normal resets)
set -euo pipefail

MODE="${1:-}"
case "$MODE" in
  normal | anomaly | pressure_drop | bad_asset) ;;
  *)
    echo "usage: $0 <normal|anomaly|pressure_drop|bad_asset>" >&2
    exit 2
    ;;
esac

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
source "$ROOT/scripts/lib/demo-compose.sh"

if [ "$MODE" = "bad_asset" ]; then
  SIMULATOR_CONTAINER="$("${DEMO_COMPOSE[@]}" ps -q simulator)"
  if [ -z "$SIMULATOR_CONTAINER" ] || \
      [ "$(docker inspect --format '{{.State.Running}}' "$SIMULATOR_CONTAINER" 2>/dev/null)" != "true" ]; then
    echo "REFUSED: item 1.5 requires the normal simulator service to be running" >&2
    exit 1
  fi
  SIMULATOR_MODE="$(docker inspect --format '{{range .Config.Env}}{{println .}}{{end}}' \
    "$SIMULATOR_CONTAINER" | sed -n 's/^FAULT_MODE=//p')"
  if [ "$SIMULATOR_MODE" != "normal" ]; then
    echo "REFUSED: item 1.5 requires FAULT_MODE=normal; running mode is ${SIMULATOR_MODE:-unknown}" >&2
    exit 1
  fi
  ITEM15_RUN_ID="${RUN_ID:-item15-$(date -u +%Y%m%dT%H%M%SZ)-$$}"
  echo "→ publishing one invalid-Asset-ID MQTT envelope as run $ITEM15_RUN_ID …"
  "${DEMO_COMPOSE[@]}" run --rm --no-deps \
    -e "RUN_ID=$ITEM15_RUN_ID" -e "FAULT_MODE=normal" \
    simulator python -m app.inject_bad_asset
  echo "✓ one bad envelope PUBACKed; the normal simulator remained running"
  exit 0
fi

echo "→ switching simulator to FAULT_MODE=$MODE …"
SIMULATOR_RUN_ID="${DEMO_SCENARIO_SIMULATOR_RUN_ID:-}"
if [ -n "$SIMULATOR_RUN_ID" ]; then
  if [[ ! "$SIMULATOR_RUN_ID" =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]{0,127}$ ]]; then
    echo "REFUSED: invalid DEMO_SCENARIO_SIMULATOR_RUN_ID" >&2
    exit 2
  fi
  RUN_ID="$SIMULATOR_RUN_ID" FAULT_MODE="$MODE" \
    "${DEMO_COMPOSE[@]}" up -d simulator >/dev/null
else
  FAULT_MODE="$MODE" "${DEMO_COMPOSE[@]}" up -d simulator >/dev/null
fi
echo "✓ simulator recreated with FAULT_MODE=$MODE"
if [ -n "$SIMULATOR_RUN_ID" ]; then
  echo "  simulator run_id: $SIMULATOR_RUN_ID"
fi
echo "  (allow ~10-15s for the new run's telemetry to reach the twin / pipeline before asserting)"

# A `normal` reset must also clear anything the P0 demo DIRECTOR injected
# (POST /api/demo/scenario) — restarting the simulator alone leaves `source='DEMO'`
# rows steering the twin. Best-effort: skipped silently when the API is down or
# DEMO_CONTROLS is off (403), both states in which no director rows can be fresh.
if [ "$MODE" = "normal" ]; then
  API_BASE="${API_BASE:-http://localhost:8000}"
  director_response=""
  if director_response=$(curl -sf --connect-timeout 2 --max-time 10 -X POST \
      "$API_BASE/api/demo/scenario" \
      -H 'content-type: application/json' \
      -d '{"mode":"normal","target":"P-2"}' 2>/dev/null); then
    echo "✓ demo director reset (P-2 window steered healthy)"
    if [ "${DEMO_SCENARIO_REQUIRE_DIRECTOR_RESET:-0}" = "1" ]; then
      if ! director_run_id=$(python3 - "$director_response" <<'PY'
import json
import sys

body = json.loads(sys.argv[1])
run_id = body.get("run_id")
valid = (
    body.get("mode") == "normal"
    and body.get("target") == "P-2"
    and isinstance(run_id, str)
    and bool(run_id)
)
if not valid:
    raise SystemExit(1)
print(run_id)
PY
      ); then
        echo "✗ demo director reset returned an invalid normal/P-2 response" >&2
        exit 1
      fi
      echo "DEMO_DIRECTOR_RESET_RUN_ID=$director_run_id"
    fi
  elif [ "${DEMO_SCENARIO_REQUIRE_DIRECTOR_RESET:-0}" = "1" ]; then
    echo "✗ demo director reset failed; refusing to claim a POC-ready baseline" >&2
    exit 1
  fi
fi
