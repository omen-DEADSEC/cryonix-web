#!/usr/bin/env bash
# Fills in the values that only exist after the first Terraform apply:
#   lb-ip-not-set       -> the load balancer's public IP (Terraform output "public_ip")
#   account-id-not-set  -> your 12-digit AWS account ID (backups bucket name)
# in every Kubernetes file that uses them. Then commit the change through a pull request.
#
# Usage (from the repository root):  bash infra/scripts/set-public-ip.sh 13.233.10.20 123456789012
set -euo pipefail

ip="${1:-}"
account="${2:-}"
[[ "$ip" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "usage: $0 <public-ip> <aws-account-id>" >&2; exit 1; }
[[ "$account" =~ ^[0-9]{12}$ ]] || { echo "the AWS account ID must be 12 digits" >&2; exit 1; }

cd "$(git rev-parse --show-toplevel)"
mapfile -t files < <(grep -rl -e 'lb-ip-not-set' -e 'account-id-not-set' infra/k8s)
[ "${#files[@]}" -gt 0 ] || { echo "nothing to change: placeholders already filled in"; exit 0; }

for f in "${files[@]}"; do
  sed -i -e "s/lb-ip-not-set/${ip}/g" -e "s/account-id-not-set/${account}/g" "$f"
  echo "updated $f"
done

echo
echo "Addresses:"
for name in cryonix staging argocd grafana; do echo "  http://${name}.${ip}.nip.io"; done
echo
echo "Next: git switch -c chore/set-public-ip && git commit -am 'chore: set public IP ${ip}' && git push -u origin chore/set-public-ip"
echo "      then open a pull request into develop."
