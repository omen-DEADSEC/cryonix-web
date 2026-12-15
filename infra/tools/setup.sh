#!/usr/bin/env bash
# =============================================================================================
# Cryonix tools server setup (Jenkins + SonarQube). Run once on the EC2 server "cryonix-tools"
# (Ubuntu 24.04) after the console checklist in infra/terraform/README.md:
#
#   ssh -i cryonix-key.pem ubuntu@<tools-public-ip>
#   curl -fsSL https://raw.githubusercontent.com/omen-DEADSEC/cryonix-web/main/infra/tools/setup.sh \
#     | sudo bash -s -- main
#
# Safe to run again (for example to add a token you skipped): existing values are kept, only
# missing ones are asked for. All secrets go to /opt/cryonix/jenkins.env (root-only) and from
# there into Jenkins's credential store; nothing secret is written to Git.
# =============================================================================================
set -euo pipefail

REF="${1:-main}"
REPO_URL="https://github.com/omen-DEADSEC/cryonix-web.git"
ROOT=/opt/cryonix
ENV_FILE="$ROOT/jenkins.env"

log() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
die() {
  printf '\033[1;31mERROR: %s\033[0m\n' "$*" >&2
  exit 1
}

[ "$(id -u)" -eq 0 ] || die "run as root (sudo)"
grep -q 'Ubuntu' /etc/os-release || die "expected Ubuntu"

# ---------- 1. Packages: Docker Engine + Compose from Docker's repository ----------
log "Installing Docker Engine and tools"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q ca-certificates curl gnupg git jq openssl
if ! command -v docker >/dev/null; then
  install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
  echo "deb [arch=amd64 signed-by=/etc/apt/keyrings/docker.asc] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
    >/etc/apt/sources.list.d/docker.list
  apt-get update -q
  apt-get install -y -q docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
fi
systemctl enable --now docker

# ---------- 2. System settings ----------
log "System settings (SonarQube needs these; swap protects builds from running out of memory)"
cat >/etc/sysctl.d/99-cryonix.conf <<'EOF'
vm.max_map_count=524288
fs.file-max=131072
EOF
sysctl --system >/dev/null
if ! swapon --show | grep -q /swapfile; then
  fallocate -l 4G /swapfile && chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile
  grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >>/etc/fstab
fi

# ---------- 3. Repository ----------
log "Fetching $REPO_URL ($REF) into $ROOT/repo"
mkdir -p "$ROOT"
if [ -d "$ROOT/repo/.git" ]; then
  git -C "$ROOT/repo" fetch -q origin "$REF" && git -C "$ROOT/repo" checkout -q -B "$REF" "origin/$REF"
else
  git clone -q --branch "$REF" "$REPO_URL" "$ROOT/repo"
fi

# ---------- 4. Secrets and settings ----------
log "Secrets and settings ($ENV_FILE)"
umask 077
touch "$ENV_FILE"
chmod 600 "$ENV_FILE"
get() { grep -E "^$1=" "$ENV_FILE" | tail -1 | cut -d= -f2- || true; }
set_value() {
  local key="$1" value="$2"
  sed -i "/^${key}=/d" "$ENV_FILE"
  printf '%s=%s\n' "$key" "$value" >>"$ENV_FILE"
}
generate() { [ -n "$(get "$1")" ] || set_value "$1" "$(openssl rand -hex "${2:-24}")"; }
ask() { # key, question, secret(yes/no)
  [ -n "$(get "$1")" ] && return 0
  local answer=""
  if [ -r /dev/tty ]; then
    if [ "$3" = yes ]; then
      read -r -s -p "$2 (Enter to skip for now): " answer </dev/tty || true
      echo
    else
      read -r -p "$2 (Enter to skip for now): " answer </dev/tty || true
    fi
  fi
  set_value "$1" "$answer"
}

generate JENKINS_ADMIN_PASSWORD 12
generate GITHUB_WEBHOOK_TOKEN 24
generate PROD_DJANGO_SECRET_KEY 32
generate PROD_POSTGRES_PASSWORD 24
generate SONAR_DB_PASSWORD 24
# SONAR_ADMIN_PASSWORD: made in step 7 (SonarQube's rules), or the one you set yourself
set_value DOCKER_GID "$(getent group docker | cut -d: -f3)"

echo "Values you created earlier (see infra/terraform/README.md and jenkins/README.md):"
ask GITHUB_TOKEN "GitHub fine-grained token for omen-DEADSEC/cryonix-web" yes
ask DOCKERHUB_TOKEN "Docker Hub access token for kernelsystems (Read, Write, Delete)" yes
ask SLACK_BOT_TOKEN "Slack bot token (xoxb-...)" yes
ask SLACK_BUDGET_WEBHOOK "Slack incoming webhook URL for the budget alarm" yes
ask CRYONIX_TFSTATE_BUCKET "Terraform state bucket name (cryonix-tfstate-<account-id>)" no
# Filled in after the first Terraform apply (infra/scripts/set-public-ip.sh prints the IP)
[ -n "$(get CRYONIX_STAGING_HOST)" ] || set_value CRYONIX_STAGING_HOST "staging.lb-ip-not-set.nip.io"
[ -n "$(get CRYONIX_ARGOCD_URL)" ] || set_value CRYONIX_ARGOCD_URL "http://argocd.lb-ip-not-set.nip.io"
[ -n "$(get SONARQUBE_TOKEN)" ] || set_value SONARQUBE_TOKEN ""
umask 022

# ---------- 5. Jenkins home ----------
mkdir -p /var/jenkins_home
chown 1000:1000 /var/jenkins_home

# ---------- 6. Build and start ----------
COMPOSE="docker compose --env-file $ENV_FILE -f $ROOT/repo/infra/tools/docker-compose.yml"
echo "JENKINS_URL=http://localhost:8080/" >"$ROOT/runtime.env"
log "Building the Jenkins image (installs all pipeline tools; takes a few minutes)"
$COMPOSE build jenkins
log "Starting SonarQube"
$COMPOSE up -d sonar-db sonarqube

log "Waiting for SonarQube (up to 5 minutes)"
for _ in $(seq 1 60); do
  [ "$(curl -fsS http://localhost:9000/api/system/status 2>/dev/null | jq -r .status 2>/dev/null)" = "UP" ] && break
  sleep 5
done
[ "$(curl -fsS http://localhost:9000/api/system/status | jq -r .status)" = "UP" ] || die "SonarQube did not start"

# ---------- 7. SonarQube: admin password, token for Jenkins, webhook back to Jenkins ----------
if [ "$(curl -fsS -u admin:admin http://localhost:9000/api/authentication/validate 2>/dev/null | jq -r .valid 2>/dev/null)" = "true" ]; then
  # Still the default password. SonarQube needs 12+ characters with upper and lower case, a digit
  # and a special character; replace a stored value that does not meet that.
  p="$(get SONAR_ADMIN_PASSWORD)"
  if [ "${#p}" -lt 12 ] || ! grep -q '[A-Z]' <<<"$p" || ! grep -q '[a-z]' <<<"$p" \
    || ! grep -q '[0-9]' <<<"$p" || ! grep -q '[^A-Za-z0-9]' <<<"$p"; then
    set_value SONAR_ADMIN_PASSWORD "Sq-$(openssl rand -hex 10)-A9"
  fi
  sonar_password="$(get SONAR_ADMIN_PASSWORD)"
  log "Replacing SonarQube's default admin password"
  curl -fsS -u admin:admin -X POST "http://localhost:9000/api/users/change_password" \
    --data-urlencode "login=admin" --data-urlencode "previousPassword=admin" \
    --data-urlencode "password=${sonar_password}" >/dev/null \
    || die "SonarQube refused the new admin password"
fi
sonar_password="$(get SONAR_ADMIN_PASSWORD)"
[ "$(curl -fsS -u "admin:${sonar_password}" http://localhost:9000/api/authentication/validate 2>/dev/null | jq -r .valid 2>/dev/null)" = "true" ] \
  || die "SonarQube does not accept SONAR_ADMIN_PASSWORD from $ENV_FILE. If you changed the admin password yourself, put it there (sudo nano $ENV_FILE) and run this script again."
sonar() { curl -fsS -u "admin:${sonar_password}" "$@"; }
if [ -z "$(get SONARQUBE_TOKEN)" ]; then
  log "Creating the SonarQube token for Jenkins"
  sonar -X POST "http://localhost:9000/api/user_tokens/revoke" --data-urlencode "name=jenkins" >/dev/null || true
  token="$(sonar -X POST "http://localhost:9000/api/user_tokens/generate" --data-urlencode "name=jenkins" | jq -r .token)"
  [ -n "$token" ] && [ "$token" != null ] || die "could not create the SonarQube token"
  umask 077
  set_value SONARQUBE_TOKEN "$token"
  umask 022
fi
if ! sonar "http://localhost:9000/api/webhooks/list" | jq -e '.webhooks[] | select(.name=="jenkins")' >/dev/null; then
  log "SonarQube webhook to Jenkins (quality gate results)"
  # SonarQube blocks webhooks to private addresses unless allowed. Allow only the Docker host
  # address, which is what host.docker.internal points to (Jenkins runs on the host network).
  gateway="$(docker network inspect bridge -f '{{(index .IPAM.Config 0).Gateway}}' 2>/dev/null || true)"
  if [ -n "$gateway" ]; then
    sonar -X POST "http://localhost:9000/api/settings/set" \
      --data-urlencode "key=sonar.validateWebhooks.allowedAddresses" --data-urlencode "values=${gateway}" >/dev/null 2>&1 \
      || sonar -X POST "http://localhost:9000/api/settings/set" \
        --data-urlencode "key=sonar.validateWebhooks.allowedAddresses" --data-urlencode "value=${gateway}" >/dev/null \
      || echo "WARNING: could not allow ${gateway} in SonarQube's webhook settings"
  fi
  # Not fatal: Jenkins starts without it (only the quality-gate wait needs it)
  answer="$(curl -sS -u "admin:${sonar_password}" -X POST "http://localhost:9000/api/webhooks/create" \
    --data-urlencode "name=jenkins" \
    --data-urlencode "url=http://host.docker.internal:8080/sonarqube-webhook/" || true)"
  jq -e '.webhook.key' >/dev/null 2>&1 <<<"$answer" \
    || echo "WARNING: SonarQube did not create the webhook: ${answer}"
fi

# ---------- 8. Start at every boot ----------
log "Installing the boot service cryonix-tools"
cat >/etc/systemd/system/cryonix-tools.service <<EOF
[Unit]
Description=Cryonix tools (Jenkins, SonarQube) + GitHub webhook address update
After=docker.service network-online.target
Wants=network-online.target
Requires=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
ExecStart=/usr/bin/bash $ROOT/repo/infra/tools/start.sh
TimeoutStartSec=600

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable cryonix-tools.service >/dev/null
systemctl restart cryonix-tools.service

log "Waiting for Jenkins (up to 5 minutes)"
for _ in $(seq 1 60); do
  code="$(curl -s -o /dev/null -w '%{http_code}' http://localhost:8080/login || true)"
  [ "$code" = "200" ] && break
  sleep 5
done

# Docker Hub login for Jenkins's own Docker client: signed-in pulls have a higher limit
dockerhub_token="$(get DOCKERHUB_TOKEN)"
if [ -n "$dockerhub_token" ]; then
  # shellcheck disable=SC2016  # expands inside the Jenkins container, where the token is set
  $COMPOSE exec -T jenkins sh -c 'echo "$DOCKERHUB_TOKEN" | docker login -u kernelsystems --password-stdin' >/dev/null \
    && echo "Jenkins is signed in to Docker Hub"
fi

ip="$(grep JENKINS_URL "$ROOT/runtime.env" | cut -d= -f2-)"
cat <<EOF

=============================================================================================
 Cryonix tools server ready
=============================================================================================
 Jenkins    ${ip}
            user: abdullah   password: $(get JENKINS_ADMIN_PASSWORD)
 SonarQube  ${ip%:8080/}:9000/
            user: admin      password: ${sonar_password}

 All values live in $ENV_FILE (root-only). To change one: edit it, then
     sudo systemctl restart cryonix-tools
 Skipped a token? Run this script again; it only asks for missing values.

 Next (infra/k8s/README.md, "First-time setup order"):
   1. Jenkins > cryonix-infra > Build with Parameters > apply
   2. infra/scripts/set-public-ip.sh <ip> <account-id>, merge; put the staging/Argo CD addresses
      in $ENV_FILE (CRYONIX_STAGING_HOST, CRYONIX_ARGOCD_URL) and restart cryonix-tools
   3. Run infra/scripts/cluster-bootstrap.sh on the k3s master, then add its kubeconfig in
      Jenkins as the Secret file credential "k8s-jenkins-kubeconfig"
=============================================================================================
EOF
