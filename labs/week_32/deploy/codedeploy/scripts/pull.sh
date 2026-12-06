#!/usr/bin/env bash
# Log in to ECR with the instance role and pull the exact image named in image.env.
set -euo pipefail
source /opt/week32/image.env   # IMAGE_URI=<account>.dkr.ecr.<region>.amazonaws.com/week32-api@sha256:...
REGISTRY="${IMAGE_URI%%/*}"
REGION="$(echo "$REGISTRY" | cut -d. -f4)"
aws ecr get-login-password --region "$REGION" | docker login --username AWS --password-stdin "$REGISTRY"
docker pull "$IMAGE_URI"
