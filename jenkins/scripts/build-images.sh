#!/usr/bin/env bash
# Builds the production images for the given services and tags them for Docker Hub.
# Nothing is pushed here. Prints the image references it built, one per line, into
# reports/images.txt.
# Usage: build-images.sh <tag-prefix> <commit> <service> [<service> ...]
#   tag-prefix: "" for CI and production, "staging-" for staging
. "$(dirname "$0")/lib.sh"

prefix="$1"
commit="$2"
shift 2
[ "$#" -gt 0 ] || die "no services given"

root="$(repo_root)"
reports="$(reports_dir)"
: >"$reports/images.txt"

for service in "$@"; do
  ref="$(image_ref "$service" "$commit" "$prefix")"
  log "Building $ref"
  docker build --pull \
    --label "org.opencontainers.image.source=https://github.com/${GITHUB_REPOSITORY}" \
    --label "org.opencontainers.image.revision=$(git rev-parse HEAD)" \
    --label "org.opencontainers.image.created=$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
    -t "$ref" "$root/$service"
  echo "$ref" >>"$reports/images.txt"
done
