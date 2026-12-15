#!/usr/bin/env bash
# Creates or updates the GitHub webhook of omen-DEADSEC/cryonix-web so that pushes reach Jenkins
# at this server's current address. Needs GITHUB_TOKEN (fine-grained, "Webhooks: read and write")
# and GITHUB_WEBHOOK_TOKEN in /opt/cryonix/jenkins.env.
# Usage: github-webhook.sh <public-ip>
set -euo pipefail

ip="${1:?usage: github-webhook.sh <public-ip>}"
# shellcheck source=/dev/null
. "${CRYONIX_ENV_FILE:-/opt/cryonix/jenkins.env}"
[ -n "${GITHUB_TOKEN:-}" ] || { echo "GITHUB_TOKEN is empty in /opt/cryonix/jenkins.env; skipping webhook" >&2; exit 1; }

repo="omen-DEADSEC/cryonix-web"
api="${GITHUB_API_URL:-https://api.github.com}/repos/${repo}/hooks"
url="http://${ip}:8080/generic-webhook-trigger/invoke?token=${GITHUB_WEBHOOK_TOKEN}"
gh() {
  curl -fsS -H "Authorization: Bearer ${GITHUB_TOKEN}" -H "Accept: application/vnd.github+json" \
    -H "X-GitHub-Api-Version: 2022-11-28" "$@"
}

config="$(jq -n --arg u "$url" '{url: $u, content_type: "json", insecure_ssl: "0"}')"
hook_id="$(gh "$api" | jq -r '[.[] | select(.config.url // "" | contains("/generic-webhook-trigger/invoke"))][0].id // empty')"

if [ -n "$hook_id" ]; then
  gh -X PATCH -d "$config" "$api/$hook_id/config" >/dev/null
  echo "GitHub webhook $hook_id now points to http://${ip}:8080/"
else
  body="$(jq -n --argjson c "$config" '{name: "web", active: true, events: ["push"], config: $c}')"
  hook_id="$(gh -X POST -d "$body" "$api" | jq -r .id)"
  echo "GitHub webhook $hook_id created for http://${ip}:8080/"
fi
