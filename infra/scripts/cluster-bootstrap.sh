#!/usr/bin/env bash
# =============================================================================================
# Cryonix cluster bootstrap: run ONCE on the k3s master after the first infrastructure pipeline
# run has created the servers (and again only to repair or upgrade the platform).
#
#   ssh -i cryonix-key.pem ubuntu@<master-public-ip>
#   curl -fsSL https://raw.githubusercontent.com/omen-DEADSEC/cryonix-web/main/infra/scripts/cluster-bootstrap.sh \
#     | sudo bash -s -- main
#
# It installs: namespaces + Jenkins access, NGINX Gateway Fabric (NodePort 30080), EBS disk
# driver, Cluster Autoscaler, Prometheus + Grafana, Argo CD (+ Slack notifications) and the Argo CD
# applications cryonix-platform and cryonix-production. At the end it prints the Argo CD admin
# password and writes the kubeconfig that Jenkins needs (/root/jenkins-kubeconfig.yaml).
#
# Optional: SLACK_BOT_TOKEN=xoxb-... in the environment (otherwise it asks; Enter skips Slack).
# =============================================================================================
set -euo pipefail

REF="${1:-main}"
REPO="https://github.com/omen-DEADSEC/cryonix-web.git"
MASTER_IP="10.20.1.10"
export KUBECONFIG=/etc/rancher/k3s/k3s.yaml

log() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
die() {
  printf '\033[1;31mERROR: %s\033[0m\n' "$*" >&2
  exit 1
}

[ "$(id -u)" -eq 0 ] || die "run as root (sudo)"
[ -f "$KUBECONFIG" ] || die "k3s is not installed here; run this on the k3s master"
command -v kubectl >/dev/null || die "kubectl not found (k3s installs it)"

log "Tools"
export DEBIAN_FRONTEND=noninteractive
apt-get install -y -q git jq >/dev/null

work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
log "Fetching $REPO ($REF)"
git clone -q --depth 1 --branch "$REF" "$REPO" "$work/repo"
cd "$work/repo/infra/k8s"

log "Waiting for the master node to be Ready"
kubectl wait --for=condition=Ready "node/$(hostname)" --timeout=300s

# Server-side apply twice: the first pass creates the CustomResourceDefinitions (some are too
# large for normal apply), the second creates the resources that use them.
apply_dir() {
  local dir="$1" file
  file="$work/$(echo "$1" | tr '/' '-').yaml"
  log "Building $dir"
  kubectl kustomize "$dir" >"$file"
  log "Applying $dir ($(grep -c '^kind:' "$file") resources)"
  kubectl apply --server-side --force-conflicts --field-manager=cryonix-bootstrap -f "$file" >/dev/null 2>&1 || true
  kubectl wait --for condition=established --timeout=180s crd --all >/dev/null
  kubectl apply --server-side --force-conflicts --field-manager=cryonix-bootstrap -f "$file" >/dev/null
}

apply_dir platform
apply_dir platform/argocd

log "Waiting for Argo CD"
kubectl -n argocd rollout status deployment/argocd-server --timeout=10m
kubectl -n argocd rollout status deployment/argocd-repo-server --timeout=10m
kubectl -n argocd rollout status statefulset/argocd-application-controller --timeout=10m

log "Slack for Argo CD notifications"
token="${SLACK_BOT_TOKEN:-}"
if [ -z "$token" ] && [ -r /dev/tty ]; then
  read -r -s -p "Slack bot token (xoxb-..., Enter to skip): " token </dev/tty || true
  echo
fi
if [ -n "$token" ]; then
  kubectl -n argocd create secret generic argocd-notifications-secret \
    --from-literal=slack-token="$token" --dry-run=client -o yaml | kubectl apply -f - >/dev/null
  kubectl -n argocd rollout restart deployment/argocd-notifications-controller >/dev/null
  echo "Slack notifications enabled"
else
  echo "Skipped. Later: kubectl -n argocd create secret generic argocd-notifications-secret --from-literal=slack-token=xoxb-..."
fi

log "Argo CD applications"
kubectl apply -f argocd/platform.yaml -f argocd/cryonix-production.yaml

log "Waiting for the Gateway and the platform"
kubectl -n nginx-gateway rollout status deployment/nginx-gateway --timeout=10m || true
kubectl -n kube-system rollout status deployment/ebs-csi-controller --timeout=10m || true
kubectl -n kube-system rollout status deployment/cluster-autoscaler --timeout=10m || true
kubectl -n monitoring rollout status deployment/grafana --timeout=10m || true
kubectl -n nginx-gateway wait --for=condition=Programmed gateway/cryonix --timeout=5m || true
kubectl -n nginx-gateway get gateway,svc -o wide || true

log "Kubeconfig for Jenkins (service account cryonix-ci/jenkins, limited rights)"
for _ in $(seq 1 30); do
  jenkins_token="$(kubectl -n cryonix-ci get secret jenkins-token -o jsonpath='{.data.token}' 2>/dev/null | base64 -d || true)"
  [ -n "$jenkins_token" ] && break
  sleep 2
done
[ -n "$jenkins_token" ] || die "the Jenkins token was not created"
ca="$(kubectl -n cryonix-ci get secret jenkins-token -o jsonpath='{.data.ca\.crt}')"
umask 077
cat >/root/jenkins-kubeconfig.yaml <<EOF
apiVersion: v1
kind: Config
clusters:
  - name: cryonix
    cluster:
      server: https://${MASTER_IP}:6443
      certificate-authority-data: ${ca}
users:
  - name: jenkins
    user:
      token: ${jenkins_token}
contexts:
  - name: jenkins@cryonix
    context: { cluster: cryonix, user: jenkins }
current-context: jenkins@cryonix
EOF
echo "Written to /root/jenkins-kubeconfig.yaml"

argocd_password="$(kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath='{.data.password}' 2>/dev/null | base64 -d || true)"

cat <<EOF

=============================================================================================
 Cryonix cluster bootstrap finished
=============================================================================================
 Argo CD:  http://argocd.<load-balancer-ip>.nip.io   user: admin   password: ${argocd_password:-<see argocd-initial-admin-secret>}
           (change it under User Info, then: kubectl -n argocd delete secret argocd-initial-admin-secret)
 Grafana:  http://grafana.<load-balancer-ip>.nip.io  user: admin   password: admin (you must change it)

 Jenkins credential "k8s-jenkins-kubeconfig":
   sudo base64 -w0 /root/jenkins-kubeconfig.yaml; echo
   -> copy the one long line into /opt/cryonix/jenkins.env on the tools server as
      K8S_KUBECONFIG_B64=<that line>   then: sudo systemctl restart cryonix-tools
   then delete it here:  sudo rm /root/jenkins-kubeconfig.yaml
=============================================================================================
EOF
