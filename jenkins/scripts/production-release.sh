#!/usr/bin/env bash
# Publishes a release for Argo CD: brings deploy/production up to date with main, writes the
# promoted image tags into overlays/production and pushes. History is kept (no force push), so
# every release stays in Argo CD's history for one-click rollback.
# Needs GITHUB_TOKEN (push access). Usage: production-release.sh <commit>
. "$(dirname "$0")/lib.sh"
require_env GITHUB_TOKEN

commit="$1"
branch="deploy/production"
overlay="infra/k8s/overlays/production"
remote="${RELEASE_REMOTE:-https://x-access-token:${GITHUB_TOKEN}@github.com/${GITHUB_REPOSITORY}.git}"
main_commit="$(git rev-parse HEAD)"

git config user.name "Cryonix Jenkins"
git config user.email "kernelcore.developbyomen.systems@gmail.com"

log "Preparing $branch"
parents=(-p "$main_commit")
if git ls-remote --exit-code --heads "$remote" "$branch" >/dev/null 2>&1; then
  git fetch -q "$remote" "+refs/heads/${branch}:refs/remotes/release/${branch}"
  previous="$(git rev-parse "refs/remotes/release/${branch}")"
  parents=(-p "$previous" -p "$main_commit")
  log "Previous release: $(git log -1 --format='%h %s' "$previous")"
else
  log "$branch does not exist yet; the first release starts from main"
fi

# Start from main's exact files (files deleted on main disappear here too)
git checkout -q --detach "$main_commit"
git read-tree --reset -u "$main_commit"

log "Writing image tags for release $commit"
(
  cd "$overlay"
  kustomize edit set image \
    "cryonix-backend=$(image_ref backend "$commit")" \
    "cryonix-model-service=$(image_ref model-service "$commit")" \
    "cryonix-frontend=$(image_ref frontend "$commit")"
)
kustomize build "$overlay" >/dev/null
git add "$overlay/kustomization.yaml"

# New release commit: main's files + the new tags; parents = previous release and main
message="release: ${commit}

Images (promoted unchanged from staging):
  $(image_ref backend "$commit")
  $(image_ref model-service "$commit")
  $(image_ref frontend "$commit")
Code: main @ ${main_commit}"
release="$(git commit-tree "$(git write-tree)" "${parents[@]}" -m "$message")"
git checkout -q -B "$branch" "$release"

# Sanity check: apart from the image tags, deploy/production must now equal main
if ! git diff --quiet "$main_commit" HEAD -- . ":(exclude)${overlay}/kustomization.yaml"; then
  git diff --stat "$main_commit" HEAD --
  die "$branch differs from main in more than the image tags"
fi

log "Pushing $branch"
git push -q "$remote" "HEAD:refs/heads/${branch}"
git log -1 --format='%h %s' HEAD
