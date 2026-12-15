#!/usr/bin/env bash
# Creates or updates the production secrets from Jenkins's credential store. Values never touch
# Git or the build log. Existing pods pick up changes on their next restart.
# Needs KUBECONFIG, PROD_DJANGO_SECRET_KEY, PROD_POSTGRES_PASSWORD, DOCKERHUB_USER, DOCKERHUB_TOKEN
. "$(dirname "$0")/lib.sh"
require_env KUBECONFIG PROD_DJANGO_SECRET_KEY PROD_POSTGRES_PASSWORD DOCKERHUB_USER DOCKERHUB_TOKEN

ns="$PRODUCTION_NAMESPACE"
log "Updating secrets in $ns"
kubectl -n "$ns" create secret generic cryonix-secrets \
  --from-literal=DJANGO_SECRET_KEY="$PROD_DJANGO_SECRET_KEY" \
  --from-literal=POSTGRES_PASSWORD="$PROD_POSTGRES_PASSWORD" \
  --dry-run=client -o yaml | kubectl -n "$ns" apply -f -
kubectl -n "$ns" create secret docker-registry dockerhub-credentials \
  --docker-server=https://index.docker.io/v1/ \
  --docker-username="$DOCKERHUB_USER" --docker-password="$DOCKERHUB_TOKEN" \
  --dry-run=client -o yaml | kubectl -n "$ns" apply -f -
