#!/usr/bin/env bash
# Prints which services changed between two commits, one per line (backend, model-service,
# frontend). Prints all three when the old commit is unknown (new branch, first push, manual run)
# or when shared files changed (Jenkins scripts, ruff settings).
# Usage: changed-services.sh <before-commit> <after-commit>
. "$(dirname "$0")/lib.sh"

before="${1:-}"
after="${2:-HEAD}"

all() {
  # shellcheck disable=SC2086 # split the list into words on purpose
  printf '%s\n' $ALL_SERVICES
  exit 0
}

case "$before" in
  "" | 0000000000000000000000000000000000000000) all ;;
esac
git cat-file -e "${before}^{commit}" 2>/dev/null || all

files="$(git diff --name-only "$before" "$after")"
if echo "$files" | grep -qE '^(jenkins/|ruff\.toml$|\.pre-commit-config\.yaml$)'; then
  all
fi
for service in $ALL_SERVICES; do
  if echo "$files" | grep -q "^${service}/"; then
    echo "$service"
  fi
done
