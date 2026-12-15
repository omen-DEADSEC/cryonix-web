#!/usr/bin/env bash
# Runs the k6 load test against staging and watches the autoscaler while it runs.
# Passes when k6's limits hold (under 1% errors, p95 under 1.5 s) and, if REQUIRE_SCALE_UP=true,
# the backend autoscaler added at least one copy. Writes reports/autoscaling.txt.
# Needs KUBECONFIG. Usage: load-test.sh <public-host>
. "$(dirname "$0")/lib.sh"
require_env KUBECONFIG

host="$1"
ns="$STAGING_NAMESPACE"
reports="$(reports_dir)"
watch_file="$reports/autoscaling.txt"
: >"$watch_file"

min_backend="$(kubectl -n "$ns" get hpa backend -o jsonpath='{.spec.minReplicas}')"
log "Backend autoscaler before the test: minimum $min_backend copies"

# Record replicas and node count every 15 s while k6 runs
(
  while true; do
    {
      date -u +%H:%M:%S
      kubectl -n "$ns" get hpa --no-headers 2>/dev/null \
        -o custom-columns='NAME:.metadata.name,CURRENT:.status.currentReplicas,DESIRED:.status.desiredReplicas,CPU%:.status.currentMetrics[0].resource.current.averageUtilization'
      echo "nodes: $(kubectl get nodes --no-headers 2>/dev/null | wc -l)"
      echo
    } >>"$watch_file"
    sleep 15
  done
) &
watcher=$!
trap 'kill $watcher 2>/dev/null || true' EXIT

log "k6 load test (peak ${PEAK_USERS:-60} users, about 7 minutes)"
k6_status=0
(cd "$(repo_root)" && k6 run --quiet --no-usage-report -e BASE_URL="http://${host}" -e PEAK_USERS="${PEAK_USERS:-60}" \
  jenkins/scripts/load-test.js) || k6_status=$?

kill "$watcher" 2>/dev/null || true
max_backend="$(awk '$1 == "backend" && $2 ~ /^[0-9]+$/ { if ($2 > m) m = $2 } END { print m + 0 }' "$watch_file")"
log "Autoscaling during the test (full log in reports/autoscaling.txt)"
echo "backend copies: minimum $min_backend, highest seen $max_backend"
grep '^nodes:' "$watch_file" | sort -u

[ "$k6_status" -eq 0 ] || die "load test limits were not met (k6 exit code $k6_status)"
if [ "${REQUIRE_SCALE_UP:-true}" = "true" ] && [ "$max_backend" -le "$min_backend" ]; then
  die "the backend autoscaler did not add any copies under load"
fi
log "Load test passed"
