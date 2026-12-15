#!/usr/bin/env bash
# Updates the tools server after changes to infra/tools in Git: pulls the branch, rebuilds the
# Jenkins image (new plugins/tools/configuration) and restarts. Jobs, builds and credentials stay.
# Usage on the server: sudo bash /opt/cryonix/repo/infra/tools/update.sh [branch]
set -euo pipefail
REF="${1:-main}"
ROOT=/opt/cryonix
[ "$(id -u)" -eq 0 ] || { echo "run as root (sudo)" >&2; exit 1; }

git -C "$ROOT/repo" fetch -q origin "$REF"
git -C "$ROOT/repo" checkout -q -B "$REF" "origin/$REF"
docker compose --env-file "$ROOT/jenkins.env" -f "$ROOT/repo/infra/tools/docker-compose.yml" build --pull jenkins
systemctl restart cryonix-tools
echo "Updated to $(git -C "$ROOT/repo" log -1 --format='%h %s')"
