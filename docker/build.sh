#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export SCOUT_UID="$(id -u)" SCOUT_GID="$(id -g)"
docker compose -f docker-compose.yml build scout
exec ./run.sh compile
