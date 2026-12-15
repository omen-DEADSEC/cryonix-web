#!/usr/bin/env bash
# Docker Hub tag housekeeping for the single private repository kernelsystems/cryonix-images.
# Needs DOCKERHUB_USER and DOCKERHUB_TOKEN (a personal access token with Read, Write, Delete).
#
# Usage:
#   dockerhub.sh list                         all tags, newest first: "<tag> <last_updated>"
#   dockerhub.sh exists <tag>                 exit 0 if the tag exists
#   dockerhub.sh delete <tag>                 delete one tag
#   dockerhub.sh keep-latest <prefix> <n>     keep the n newest tags starting with prefix, delete older
#   dockerhub.sh delete-matching <regex>      delete every tag matching an extended regex
#   dockerhub.sh delete-older-than <prefix> <days>
. "$(dirname "$0")/lib.sh"

API="https://hub.docker.com/v2"
REPO_API="$API/namespaces/${DOCKERHUB_NAMESPACE}/repositories/${DOCKERHUB_REPO}"
TOKEN=""

auth() {
  [ -n "$TOKEN" ] && return 0
  require_env DOCKERHUB_USER DOCKERHUB_TOKEN
  local body
  body="$(jq -n --arg u "$DOCKERHUB_USER" --arg p "$DOCKERHUB_TOKEN" '{identifier: $u, secret: $p}')"
  TOKEN="$(curl -fsS -H 'Content-Type: application/json' -d "$body" "$API/auth/token" | jq -r '.access_token // empty')" || true
  if [ -z "$TOKEN" ]; then
    # Older login endpoint, still offered by Docker Hub
    body="$(jq -n --arg u "$DOCKERHUB_USER" --arg p "$DOCKERHUB_TOKEN" '{username: $u, password: $p}')"
    TOKEN="$(curl -fsS -H 'Content-Type: application/json' -d "$body" "$API/users/login" | jq -r '.token // empty')"
  fi
  [ -n "$TOKEN" ] || die "Docker Hub login failed"
}

# Prints "<tag> <last_updated>" for every tag, newest first (follows paging)
list_tags() {
  auth
  local url="$REPO_API/tags?page_size=100&ordering=last_updated"
  while [ -n "$url" ] && [ "$url" != "null" ]; do
    page="$(curl -fsS -H "Authorization: Bearer $TOKEN" "$url")"
    echo "$page" | jq -r '.results[] | "\(.name) \(.last_updated)"'
    url="$(echo "$page" | jq -r '.next')"
  done | sort -k2 -r
}

delete_tag() {
  auth
  local code
  code="$(curl -sS -o /dev/null -w '%{http_code}' -X DELETE -H "Authorization: Bearer $TOKEN" "$REPO_API/tags/$1")"
  case "$code" in
    204 | 200) echo "deleted $1" ;;
    404) echo "already gone: $1" ;;
    *) die "could not delete tag $1 (HTTP $code)" ;;
  esac
}

# Reads "<tag> <date>" lines (newest first) on stdin; prints tags beyond the newest $2 with prefix $1
select_old() { grep -E "^$1" | awk -v keep="$2" 'NR > keep { print $1 }' || true; }

command="${1:-}"
shift || true
case "$command" in
  list) list_tags ;;
  exists) list_tags | awk '{print $1}' | grep -qx "$1" ;;
  delete) delete_tag "$1" ;;
  keep-latest)
    for tag in $(list_tags | select_old "$1" "$2"); do delete_tag "$tag"; done
    ;;
  delete-matching)
    for tag in $(list_tags | awk '{print $1}' | grep -E "$1" || true); do delete_tag "$tag"; done
    ;;
  delete-older-than)
    cutoff="$(date -u -d "$2 days ago" +%Y-%m-%dT%H:%M:%S)"
    for tag in $(list_tags | grep -E "^$1" | awk -v c="$cutoff" '$2 < c { print $1 }' || true); do
      delete_tag "$tag"
    done
    ;;
  select-old) select_old "$1" "$2" ;; # used by the tests; reads the tag list on stdin
  *) die "usage: dockerhub.sh list|exists|delete|keep-latest|delete-matching|delete-older-than ..." ;;
esac
