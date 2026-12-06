#!/usr/bin/env bash
# Fail the deployment (and let CodeDeploy roll back) unless /health answers.
set -euo pipefail
for attempt in $(seq 1 20); do
  if curl -fsS http://127.0.0.1:8032/health > /dev/null; then
    echo "healthy after ${attempt} checks"
    exit 0
  fi
  sleep 3
done
echo "service did not become healthy" >&2
exit 1
