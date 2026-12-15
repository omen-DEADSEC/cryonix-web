#!/usr/bin/env bash
# Runs at every boot of the tools server (systemd service "cryonix-tools"):
#  1. finds this server's current public IP (it changes after every stop/start)
#  2. starts Jenkins, SonarQube and its database with Jenkins's URL set to that IP
#  3. points the GitHub webhook at the new address
set -euo pipefail

ROOT=/opt/cryonix
COMPOSE="docker compose --env-file $ROOT/jenkins.env -f $ROOT/repo/infra/tools/docker-compose.yml"

imds_token=$(curl -sS -X PUT http://169.254.169.254/latest/api/token -H "X-aws-ec2-metadata-token-ttl-seconds: 60")
public_ip=$(curl -sS -H "X-aws-ec2-metadata-token: $imds_token" http://169.254.169.254/latest/meta-data/public-ipv4)
[ -n "$public_ip" ] || { echo "no public IP found" >&2; exit 1; }
echo "Public IP: $public_ip"

umask 077
echo "JENKINS_URL=http://${public_ip}:8080/" >"$ROOT/runtime.env"
chmod 0644 "$ROOT/runtime.env"

$COMPOSE up -d --remove-orphans

bash "$ROOT/repo/infra/tools/github-webhook.sh" "$public_ip" || echo "WARNING: GitHub webhook not updated (see above)"
echo "Jenkins:   http://${public_ip}:8080/"
echo "SonarQube: http://${public_ip}:9000/"
