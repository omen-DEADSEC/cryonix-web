#!/usr/bin/env bash
# Deploys one commit's staging images into the cryonix-staging namespace and waits until the
# database, the migration job and all three services are ready.
# Needs: KUBECONFIG (Jenkins's limited login), DOCKERHUB_USER, DOCKERHUB_TOKEN, STAGING_HOST
# Usage: staging-deploy.sh <commit>
. "$(dirname "$0")/lib.sh"
require_env KUBECONFIG DOCKERHUB_USER DOCKERHUB_TOKEN STAGING_HOST

commit="$1"
ns="$STAGING_NAMESPACE"
root="$(repo_root)"
k() { kubectl -n "$ns" "$@"; }

log "Checking that staging is empty"
leftover="$(k get deploy,statefulset,job,pvc -o name 2>/dev/null || true)"
[ -z "$leftover" ] || die "staging still has resources from an earlier run:
$leftover
Run the staging pipeline's clean-up (or staging-destroy.sh) first."

log "Creating secrets (fresh random values for every staging run)"
k create secret generic cryonix-secrets \
  --from-literal=DJANGO_SECRET_KEY="$(openssl rand -base64 48 | tr -d '\n')" \
  --from-literal=POSTGRES_PASSWORD="$(openssl rand -hex 24)" \
  --dry-run=client -o yaml | k apply -f -
k create secret docker-registry dockerhub-credentials \
  --docker-server=https://index.docker.io/v1/ \
  --docker-username="$DOCKERHUB_USER" --docker-password="$DOCKERHUB_TOKEN" \
  --dry-run=client -o yaml | k apply -f -

log "Setting image tags and address in a temporary copy of the staging overlay"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
cp -r "$root/infra/k8s" "$work/"
(
  cd "$work/k8s/overlays/staging"
  kustomize edit set image \
    "cryonix-backend=$(image_ref backend "$commit" staging-)" \
    "cryonix-model-service=$(image_ref model-service "$commit" staging-)" \
    "cryonix-frontend=$(image_ref frontend "$commit" staging-)"
  sed -i "s#DJANGO_PUBLIC_HOST=.*#DJANGO_PUBLIC_HOST=${STAGING_HOST}#" kustomization.yaml
)
kustomize build "$work/k8s/overlays/staging" >"$(reports_dir)/staging-manifests.yaml"

log "Applying"
k apply -f "$(reports_dir)/staging-manifests.yaml"

log "Waiting for PostGIS"
k rollout status statefulset/postgis --timeout=10m
log "Waiting for the migration job"
k wait --for=condition=complete job/migrate --timeout=10m || {
  k logs job/migrate --tail=100 || true
  die "migrations failed"
}
for d in redis model-service backend frontend; do
  log "Waiting for $d"
  k rollout status "deployment/$d" --timeout=10m
done
k get pods -o wide
log "Staging is running at http://${STAGING_HOST}"
