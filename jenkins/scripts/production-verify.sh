#!/usr/bin/env bash
# Finds the commit that was tested in staging and proves that main is exactly that code.
#  - main normally gets staging through a pull request with a merge commit: the tested commit
#    is then the merge's second parent; after a fast-forward it is main itself
#  - main's files must be identical to the tested commit's files
#  - the tested commit must carry the GitHub status "cryonix/staging = success"
#  - its three staging images must still exist on Docker Hub
# Prints the tested commit (short) on the last line. Needs GITHUB_TOKEN, DOCKERHUB_USER/TOKEN.
. "$(dirname "$0")/lib.sh"

head="$(git rev-parse HEAD)"
if git rev-parse -q --verify "HEAD^2" >/dev/null; then
  tested="$(git rev-parse "HEAD^2")"
  log "main is a merge commit; tested candidate is its second parent $(short_sha "$tested")"
else
  tested="$head"
  log "main is not a merge commit; tested candidate is main itself $(short_sha "$tested")"
fi

if ! git diff --quiet "$tested" "$head" --; then
  git diff --stat "$tested" "$head" --
  die "main differs from the staging-tested commit $(short_sha "$tested"). Only code that passed staging can be released."
fi

state="$(bash "$(dirname "$0")/github-status.sh" get "$tested" cryonix/staging)"
[ "$state" = "success" ] || die "commit $(short_sha "$tested") has not passed staging (status: $state). Run the staging pipeline and click 'Testing done' first."

short="$(short_sha "$tested")"
for service in $ALL_SERVICES; do
  tag="$(image_tag "$service" "$short" staging-)"
  bash "$(dirname "$0")/dockerhub.sh" exists "$tag" || die "staging image $tag is missing on Docker Hub"
done
log "Commit $short passed staging and main matches it exactly"
echo "$short"
