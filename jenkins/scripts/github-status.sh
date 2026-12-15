#!/usr/bin/env bash
# Reads and writes GitHub commit statuses. The staging pipeline marks a commit
# "cryonix/staging = success" when you click "Testing done"; the production pipeline refuses any
# commit without it. The mark is also visible as a check on the commit in GitHub.
# Needs GITHUB_TOKEN (fine-grained token: Contents read/write, Commit statuses read/write).
#
# Usage:
#   github-status.sh set <commit> <success|failure|pending|error> <context> <description> [url]
#   github-status.sh get <commit> <context>      prints the latest state, or "none"
. "$(dirname "$0")/lib.sh"
require_env GITHUB_TOKEN

api="https://api.github.com/repos/${GITHUB_REPOSITORY}"
curl_gh() {
  curl -fsS -H "Authorization: Bearer $GITHUB_TOKEN" -H "Accept: application/vnd.github+json" \
    -H "X-GitHub-Api-Version: 2022-11-28" "$@"
}

case "${1:-}" in
  set)
    body="$(jq -n --arg s "$3" --arg c "$4" --arg d "${5:0:140}" --arg u "${6:-}" \
      '{state: $s, context: $c, description: $d} + (if $u == "" then {} else {target_url: $u} end)')"
    curl_gh -X POST -d "$body" "$api/statuses/$2" >/dev/null
    echo "GitHub status $4 = $3 on $2"
    ;;
  get)
    curl_gh "$api/commits/$2/statuses?per_page=100" |
      jq -r --arg c "$3" '[.[] | select(.context == $c)] | (first | .state) // "none"'
    ;;
  *) die "usage: github-status.sh set|get ..." ;;
esac
