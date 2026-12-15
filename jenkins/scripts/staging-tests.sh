#!/usr/bin/env bash
# End-to-end checks against staging through the real path: AWS load balancer -> NGINX Gateway Fabric ->
# services. Writes a JUnit report (reports/staging-tests.xml) so Jenkins shows each check.
# Usage: staging-tests.sh <public-host>      e.g. staging.13.233.10.20.nip.io
. "$(dirname "$0")/lib.sh"

host="$1"
base="http://${host}"
reports="$(reports_dir)"
results=()
failed=0

check() { # $1 = name, rest = command that must succeed
  local name="$1"
  shift
  if out="$("$@" 2>&1)"; then
    echo "PASS  $name"
    results+=("<testcase classname=\"staging\" name=\"$name\"/>")
  else
    echo "FAIL  $name"
    echo "$out" | head -20
    failed=$((failed + 1))
    results+=("<testcase classname=\"staging\" name=\"$name\"><failure>$(echo "$out" | head -20 | sed 's/&/\&amp;/g; s/</\&lt;/g')</failure></testcase>")
  fi
}

get() { curl -fsS --max-time 15 "$@"; }
status_of() { curl -s -o /dev/null -w '%{http_code}' --max-time 15 "$@"; }

log "Waiting for $base to answer through the load balancer"
for _ in $(seq 1 60); do
  [ "$(status_of "$base/api/health/live/")" = "200" ] && break
  sleep 5
done

health="$(get "$base/api/health/" || true)"
export health

database_ok() { echo "$health" | jq -e '.database.ok == true and (.database.postgis | length > 0)'; }
model_ok() { echo "$health" | jq -e '.model_service.ok == true'; }
page_is_app() { curl -fsS --max-time 15 "$base$1" | grep -q '<title>Cryonix</title>'; }
status_is() { test "$(status_of "$base$1")" = "$2"; }
has_header() { curl -fsSI --max-time 15 "$base$1" | grep -qi "$2"; }
other_host_not_served() { ! curl -fsS --max-time 15 -H 'Host: not-cryonix.example' "$base/" | grep -q '<title>Cryonix</title>'; }

check "backend liveness" status_is /api/health/live/ 200
check "backend readiness" status_is /api/health/ 200
check "PostGIS connected" database_ok
check "model service reachable from backend" model_ok
check "React app served" page_is_app /
check "React route falls back to the app" page_is_app /lakes/42
check "Django admin static files" status_is /static/admin/css/base.css 200
check "Django admin login page" status_is /admin/login/ 200
check "unknown API path returns 404" status_is /api/does-not-exist/ 404
check "frontend security headers" has_header / 'x-content-type-options: nosniff'
check "unknown host is not served the app" other_host_not_served

{
  echo '<?xml version="1.0" encoding="UTF-8"?>'
  echo "<testsuite name=\"staging-end-to-end\" tests=\"${#results[@]}\" failures=\"$failed\">"
  printf '%s\n' "${results[@]}"
  echo '</testsuite>'
} >"$reports/staging-tests.xml"

[ "$failed" -eq 0 ] || die "$failed staging check(s) failed"
log "All staging checks passed"
