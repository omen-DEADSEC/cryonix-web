#!/usr/bin/env bash
# Shared settings and helpers for all Cryonix pipeline scripts. Source it: . jenkins/scripts/lib.sh
set -euo pipefail

# ---------- Fixed project settings ----------
export DOCKERHUB_NAMESPACE="${DOCKERHUB_NAMESPACE:-kernelsystems}"
export DOCKERHUB_REPO="${DOCKERHUB_REPO:-cryonix-images}"
export IMAGE_REPO="docker.io/${DOCKERHUB_NAMESPACE}/${DOCKERHUB_REPO}"
export GITHUB_REPOSITORY="${GITHUB_REPOSITORY:-omen-DEADSEC/cryonix-web}"
export STAGING_NAMESPACE="cryonix-staging"

# Jenkins's credentials() binding names a username/password pair *_USR and *_PSW
export DOCKERHUB_USER="${DOCKERHUB_USER:-${DOCKERHUB_USR:-}}"
export DOCKERHUB_TOKEN="${DOCKERHUB_TOKEN:-${DOCKERHUB_PSW:-}}"
export PRODUCTION_NAMESPACE="cryonix-production"

# The three application services: folder name -> short name used in image tags
ALL_SERVICES="backend model-service frontend"
export ALL_SERVICES

# Base images used by tests, pinned here so every script uses the same versions
export POSTGIS_IMAGE="postgis/postgis:18-3.6"
export NODE_IMAGE="node:22-alpine"

repo_root() { git rev-parse --show-toplevel; }

# Trivy keeps one shared vulnerability database; two pipelines scanning at the same time would
# fail with "cache may be in use by another process". Runs wait for each other (max 30 min).
trivy_locked() {
  mkdir -p "${HOME}/.cache"
  flock --timeout 1800 "${HOME}/.cache/trivy.lock" trivy "$@"
}

log() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
warn() { printf '\033[1;33mWARNING: %s\033[0m\n' "$*" >&2; }
die() {
  printf '\033[1;31mERROR: %s\033[0m\n' "$*" >&2
  exit 1
}

require_env() {
  local name
  for name in "$@"; do
    [ -n "${!name:-}" ] || die "environment variable $name is not set"
  done
}

# backend -> backend, model-service -> model, frontend -> frontend
tag_name() {
  case "$1" in
    backend) echo backend ;;
    model-service) echo model ;;
    frontend) echo frontend ;;
    *) die "unknown service: $1" ;;
  esac
}

# First 7 characters of a commit id
short_sha() { git rev-parse --short=7 "${1:-HEAD}"; }

# Image tag for a service. $1 = service folder, $2 = commit (short), $3 = optional prefix
image_tag() { echo "${3:-}$(tag_name "$1")-$2"; }
image_ref() { echo "${IMAGE_REPO}:$(image_tag "$1" "$2" "${3:-}")"; }

# Directory for reports that Jenkins archives and SonarQube reads
reports_dir() {
  local dir
  dir="$(repo_root)/reports"
  mkdir -p "$dir"
  chmod 0777 "$dir"
  echo "$dir"
}
