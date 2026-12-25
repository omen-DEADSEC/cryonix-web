#!/usr/bin/env bash
# Prints why the SonarQube quality gate failed: the failed conditions and every new issue with
# its file, line and rule. Without it the build log only says "ERROR".
# Needs SONAR_HOST_URL and SONAR_AUTH_TOKEN (set by withSonarQubeEnv in the Jenkinsfile).
. "$(dirname "$0")/lib.sh"
require_env SONAR_HOST_URL SONAR_AUTH_TOKEN

project="cryonix-web"
# The token goes in through standard input, so it is not in the list of running programs
ask() { printf 'user = "%s:"\n' "$SONAR_AUTH_TOKEN" | curl -fsS --max-time 30 --config - "${SONAR_HOST_URL}/api/$1"; }

log "SonarQube quality gate: failed conditions"
ask "qualitygates/project_status?projectKey=${project}" |
  jq -r '.projectStatus.conditions[] | select(.status != "OK")
    | "\(.metricKey): \(.actualValue) (limit \(.errorThreshold))"' ||
  warn "the conditions could not be read"

log "SonarQube: new issues"
ask "issues/search?components=${project}&inNewCodePeriod=true&resolved=false&ps=100" |
  jq -r --arg prefix "${project}:" '.issues[]
    | "\(.component | ltrimstr($prefix)):\(.line // 1)  \(.rule)  \(.message)"' ||
  warn "the issues could not be read"
