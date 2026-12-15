#!/usr/bin/env bash
# Static checks of the delivery files themselves: Dockerfiles (hadolint), Kubernetes files
# (kustomize build + kubeconform schema check) and the pipeline shell scripts (shellcheck).
. "$(dirname "$0")/lib.sh"

root="$(repo_root)"
cd "$root"

log "hadolint: Dockerfiles"
hadolint --ignore DL3008 --ignore DL3013 backend/Dockerfile model-service/Dockerfile frontend/Dockerfile

log "Kubernetes: build every overlay and check against the Kubernetes schemas"
crds='https://raw.githubusercontent.com/datreeio/CRDs-catalog/main/{{.Group}}/{{.ResourceKind}}_{{.ResourceAPIVersion}}.json'
for dir in infra/k8s/overlays/staging infra/k8s/overlays/production infra/k8s/cluster; do
  echo "--- $dir"
  kustomize build "$dir" | kubeconform -strict -summary \
    -schema-location default -schema-location "$crds" -
done
kubeconform -strict -summary -schema-location default -schema-location "$crds" infra/k8s/argocd/

if [ -d infra/k8s/platform ]; then
  echo "--- infra/k8s/platform"
  kustomize build infra/k8s/platform >/dev/null
fi

log "shellcheck: pipeline scripts"
shellcheck -x -P jenkins/scripts jenkins/scripts/*.sh

log "Configuration checks passed"
