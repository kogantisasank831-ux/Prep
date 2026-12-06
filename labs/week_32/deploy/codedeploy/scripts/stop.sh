#!/usr/bin/env bash
# Stop the running container if there is one; a first deployment has none.
set -euo pipefail
docker rm -f week32-api 2>/dev/null || true
