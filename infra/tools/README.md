# infra/tools – Jenkins + SonarQube on the tools server

Runs on the EC2 server **cryonix-tools** (default VPC, created by hand: `infra/terraform/README.md`).

| Part | What | Where |
|---|---|---|
| Jenkins | Official LTS image (Java 21) + every pipeline tool, configured as code | `http://<tools-ip>:8080`, user **abdullah** |
| SonarQube | Community Build + PostgreSQL 17 | `http://<tools-ip>:9000`, user **admin** |
| Boot service | `cryonix-tools`: starts both, sets Jenkins's URL to the current IP, updates the GitHub webhook | systemd |

```
infra/tools/
├── docker-compose.yml      Jenkins (host network, server's Docker engine), SonarQube, its database
├── jenkins/
│   ├── Dockerfile          jenkins/jenkins:lts-jdk21 + docker CLI/buildx, kubectl 1.36, kustomize,
│   │                       kubeconform, hadolint, shellcheck, gitleaks, trivy, k6, terraform, AWS CLI
│   ├── plugins.txt         Jenkins plugins
│   ├── casc/jenkins.yaml   Configuration as Code: user, rights, credentials, SonarQube, Slack
│   ├── casc/jobs.groovy    the 4 pipelines with their GitHub webhook trigger
│   └── bin/sonar-scanner   runs SonarScanner's official container
├── setup.sh                one-time installer (safe to run again)
├── start.sh                run at every boot
├── github-webhook.sh       creates/updates the GitHub webhook for the current IP
└── update.sh               pull + rebuild after changes here
```

## Before you run setup.sh: tokens to create

| Token | Where | Permissions |
|---|---|---|
| GitHub fine-grained token | github.com → Settings → Developer settings → Fine-grained tokens → *Only select repositories*: `cryonix-web` | Contents: **Read and write** · Commit statuses: **Read and write** · Webhooks: **Read and write** |
| Docker Hub access token | hub.docker.com → Account settings → Personal access tokens | **Read, Write, Delete** |
| Slack bot token (`xoxb-…`) | api.slack.com/apps → your *Cryonix* app → OAuth & Permissions → Bot Token Scopes: **chat:write** → Install to workspace. Then in Slack: `/invite @Cryonix` in `#finalyearproject` | – |
| Slack incoming webhook | same app → Incoming Webhooks (see `infra/terraform/README.md`, step 6) | – |
| Terraform state bucket name | the S3 bucket from the console checklist | – |

You can press Enter to skip any of them and run `setup.sh` again later.

## Install (once)

```bash
ssh -i cryonix-key.pem ubuntu@<tools-public-ip>
curl -fsSL https://raw.githubusercontent.com/omen-DEADSEC/cryonix-web/main/infra/tools/setup.sh | sudo bash -s -- main
```
(Until `chore/devops-setup` is merged, use that branch name instead of `main` in both places.)

It installs Docker, builds the Jenkins image (a few minutes), starts SonarQube, sets SonarQube's
admin password, creates SonarQube's token for Jenkins and its webhook back to Jenkins, installs
the boot service and prints both logins. Generated automatically: Jenkins admin password, GitHub
webhook token, production Django secret key and database password, SonarQube passwords.

## Daily use

- Start the server in the EC2 console → everything starts by itself, and the GitHub webhook
  follows the new IP. Stop it in the console when done.
- Change a value: `sudo nano /opt/cryonix/jenkins.env` → `sudo systemctl restart cryonix-tools`.
- After changing files in `infra/tools/` and merging: `sudo bash /opt/cryonix/repo/infra/tools/update.sh main`.
- Logs: `sudo docker compose -f /opt/cryonix/repo/infra/tools/docker-compose.yml logs -f jenkins`.

Configuration lives in `casc/` and is re-applied at every start, so changes made by clicking in
Jenkins's settings are lost on restart. All credentials and settings come from `/opt/cryonix/jenkins.env`, including the cluster login
`K8S_KUBECONFIG_B64` (filled in after `cluster-bootstrap.sh`). Do not add credentials by hand.

## If Jenkins does not start

`sudo docker compose -f /opt/cryonix/repo/infra/tools/docker-compose.yml logs jenkins | grep -i -A5 "casc\|severe"`
shows Configuration-as-Code errors (for example a plugin setting that changed name).
