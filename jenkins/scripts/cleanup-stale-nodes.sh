#!/usr/bin/env bash
# After power-on: waits for the Kubernetes API, then deletes worker nodes that are no longer
# Ready AND whose EC2 instance is gone (workers are replaced at every power cycle). Pods on a
# deleted node are rescheduled at once instead of waiting minutes for Kubernetes to give up.
# A node whose instance still exists is never touched (it may just be booting).
# Needs KUBECONFIG (Jenkins's login) and the AWS CLI with the server's IAM role.
. "$(dirname "$0")/lib.sh"
require_env KUBECONFIG
region="${AWS_REGION:-ap-southeast-2}"

log "Waiting for the Kubernetes API (the master may still be booting)"
for _ in $(seq 1 60); do
  kubectl get --raw /readyz >/dev/null 2>&1 && break
  sleep 10
done
kubectl get --raw /readyz >/dev/null || die "the Kubernetes API did not come up within 10 minutes"

log "Looking for dead worker nodes"
deleted=0
while read -r node ready provider; do
  [ "$ready" = "True" ] && continue
  instance="${provider##*/}"
  if [ -z "$instance" ] || [ "$instance" = "$provider" ]; then
    warn "$node has no AWS provider ID; leaving it"
    continue
  fi
  state="$(aws ec2 describe-instances --region "$region" --instance-ids "$instance" \
    --query 'Reservations[0].Instances[0].State.Name' --output text 2>/dev/null || echo gone)"
  case "$state" in
    running | pending)
      echo "keep   $node ($instance is $state)"
      ;;
    *)
      echo "delete $node ($instance is $state)"
      kubectl delete node "$node" --wait=false
      deleted=$((deleted + 1))
      ;;
  esac
done < <(kubectl get nodes -l cryonix.io/role=worker --no-headers \
  -o custom-columns='NAME:.metadata.name,READY:.status.conditions[?(@.type=="Ready")].status,PROVIDER:.spec.providerID')

log "Removed $deleted dead worker node(s)"
kubectl get nodes -o wide
