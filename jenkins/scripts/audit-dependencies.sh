#!/usr/bin/env bash
# Known-vulnerability check of third-party packages. Python packages (pip-audit): fails on any
# known vulnerability that has a fixed version; one without a fix yet is shown as a warning
# (pip-audit-check.py, same rule as Trivy's --ignore-unfixed). npm packages (npm audit,
# production only): fails on high or critical ones.
# Usage: audit-dependencies.sh <service> [<service> ...]
. "$(dirname "$0")/lib.sh"

root="$(repo_root)"
reports="$(reports_dir)"
# shellcheck disable=SC2086 # split the list into words on purpose
[ "$#" -gt 0 ] || set -- $ALL_SERVICES

python_audit() { # $1 = service folder, $2 = requirements file inside it
  log "pip-audit: $1"
  rm -f "$reports/$1-audit.json"
  # pip-audit exits non-zero whenever it finds anything; the JSON report decides instead.
  # No report at all (pip-audit could not run) fails the stage.
  docker run --rm -v "$root/$1:/src:ro" -v "$reports:/reports" \
    -v "$root/jenkins/scripts/pip-audit-check.py:/check.py:ro" -w /src python:3.12-slim sh -c "
    pip install -q --disable-pip-version-check --root-user-action=ignore pip-audit &&
    { pip-audit --progress-spinner off -r $2 -f json -o /reports/$1-audit.json || true; } &&
    python3 /check.py /reports/$1-audit.json"
}

for service in "$@"; do
  case "$service" in
    backend) python_audit backend requirements/production.txt ;;
    model-service) python_audit model-service requirements.txt ;;
    frontend)
      log "npm audit: frontend"
      docker run --rm --user "$(id -u):$(id -g)" -e HOME=/tmp -e npm_config_cache=/tmp/.npm \
        -v "$root/frontend:/app:ro" -w /app "$NODE_IMAGE" \
        npm audit --omit=dev --audit-level=high
      ;;
    *) die "unknown service: $service" ;;
  esac
done
log "No known vulnerable dependencies"
