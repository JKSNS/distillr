#!/usr/bin/env bash
# Runs today's digest from cron (see distillr.cron): loads .env, builds and delivers
# the digest, and logs when it starts and finishes
set -euo pipefail

# The repo root is two levels up from examples/cron/
REPO_DIR="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$REPO_DIR"

# Settings in .env apply to this run when the file exists
if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  . ./.env
  set +a
fi

echo "[$(date -u +%FT%TZ)] distillr run starting in $REPO_DIR"
distillr run --deliver file,discord
echo "[$(date -u +%FT%TZ)] distillr run done"
