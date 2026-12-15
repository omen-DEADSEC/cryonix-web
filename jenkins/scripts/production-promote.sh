#!/usr/bin/env bash
# Gives the exact staging-tested images their production tags, without rebuilding:
#   staging-backend-<commit> -> backend-<commit> (same image digest), and so on.
# Docker Hub copies the manifest on its side; no image layers are downloaded.
# Needs to be logged in to Docker Hub (docker login). Usage: production-promote.sh <commit>
. "$(dirname "$0")/lib.sh"

commit="$1"
reports="$(reports_dir)"
: >"$reports/images.txt"
for service in $ALL_SERVICES; do
  from="$(image_ref "$service" "$commit" staging-)"
  to="$(image_ref "$service" "$commit")"
  log "Promoting $from -> $to"
  docker buildx imagetools create --tag "$to" "$from"
  from_digest="$(docker buildx imagetools inspect "$from" --format '{{json .Manifest.Digest}}')"
  to_digest="$(docker buildx imagetools inspect "$to" --format '{{json .Manifest.Digest}}')"
  [ "$from_digest" = "$to_digest" ] || die "digest changed while promoting $service"
  echo "$to  $to_digest" | tee -a "$reports/promoted.txt"
  echo "$to" >>"$reports/images.txt"
done
