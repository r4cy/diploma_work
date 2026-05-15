#!/usr/bin/env bash
set -e

BACKEND_URL="${BACKEND_URL:-http://localhost:8000}"
USERS="${USERS:-10}"
SPAWN_RATE="${SPAWN_RATE:-2}"
RUN_TIME="${RUN_TIME:-60s}"

echo "Running load test against $BACKEND_URL"
echo "Users: $USERS, Spawn rate: $SPAWN_RATE/s, Duration: $RUN_TIME"

locust \
  -f scripts/locustfile.py \
  --host "$BACKEND_URL" \
  --users "$USERS" \
  --spawn-rate "$SPAWN_RATE" \
  --run-time "$RUN_TIME" \
  --headless \
  --csv=scripts/load_test_results
