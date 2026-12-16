#!/usr/bin/env bash
# Trivy scan of every image listed in reports/images.txt (or given as arguments).
# Fails on CRITICAL vulnerabilities that already have a fix; HIGH ones are reported only.
. "$(dirname "$0")/lib.sh"

reports="$(reports_dir)"
if [ "$#" -eq 0 ]; then
  mapfile -t images <"$reports/images.txt"
  set -- "${images[@]}"
fi
[ "$#" -gt 0 ] || die "no images to scan"

status=0
for image in "$@"; do
  name="${image##*:}"
  log "Trivy: $image"
  trivy_locked image --quiet --scanners vuln --severity HIGH,CRITICAL --ignore-unfixed \
    --format table "$image" | tee "$reports/trivy-${name}.txt"
  if ! trivy_locked image --quiet --scanners vuln --severity CRITICAL --ignore-unfixed \
    --exit-code 1 --format json --output "$reports/trivy-${name}.json" "$image"; then
    warn "$image has CRITICAL vulnerabilities with a fix available"
    status=1
  fi
done
[ "$status" -eq 0 ] || die "image scan failed"
log "Image scan passed"
