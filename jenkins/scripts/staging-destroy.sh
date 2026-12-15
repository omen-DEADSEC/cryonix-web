#!/usr/bin/env bash
# Deletes everything the staging run created in cryonix-staging: workloads, jobs, services,
# HTTP route, autoscalers, policies, secrets, configs and the database disk (its EBS volume is
# deleted with it). The namespace itself, its size cap and Jenkins's access stay.
# Needs KUBECONFIG.
. "$(dirname "$0")/lib.sh"
require_env KUBECONFIG

ns="$STAGING_NAMESPACE"
k() { kubectl -n "$ns" "$@"; }

log "Deleting all staging resources"
k delete httproutes.gateway.networking.k8s.io,hpa,networkpolicy,pdb,job,deployment,statefulset,service --all --wait=true --timeout=5m --ignore-not-found
k delete pvc --all --wait=true --timeout=5m --ignore-not-found
k delete secret,configmap,serviceaccount -l app.kubernetes.io/part-of=cryonix --ignore-not-found
k delete secret cryonix-secrets dockerhub-credentials --ignore-not-found

log "Waiting for pods to finish"
k wait --for=delete pod --all --timeout=5m 2>/dev/null || true

remaining="$(k get deploy,statefulset,job,pod,pvc,svc,httproutes.gateway.networking.k8s.io -o name 2>/dev/null || true)"
if [ -n "$remaining" ]; then
  echo "$remaining"
  die "staging is not empty after clean-up"
fi
log "Staging is empty"
