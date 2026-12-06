#!/usr/bin/env bash
set -euo pipefail
source /opt/week32/image.env
docker run -d --name week32-api --restart unless-stopped \
  -p 8032:8032 -e W32_EXPERIMENT=champion "$IMAGE_URI"
