#!/usr/bin/env bash
# Frontend checks in a clean Node container: install exactly from package-lock, Oxlint,
# SonarQube rules (ESLint), Prettier check, page tests (Vitest) and a production
# build. (The image build later repeats the build inside Docker.)
. "$(dirname "$0")/lib.sh"

root="$(repo_root)"

log "npm ci, Oxlint, SonarQube rules, Prettier, tests and build"
# Run as the Jenkins user so files written into the workspace stay deletable by Jenkins
docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -e npm_config_cache=/tmp/.npm \
  -v "$root/frontend:/app" -w /app "$NODE_IMAGE" sh -c "
    npm ci --no-audit --no-fund &&
    npm run check"
rm -rf "$root/frontend/dist"
log "Frontend checks passed"
