# Jenkins pipelines

| Pipeline | File | Runs on | Does |
|---|---|---|---|
| **CI** | `Jenkinsfile` (repository root) | every branch except `staging`, `main`, `deploy/production` | secret scan → lint → unit tests → SonarQube → dependency audit → image build → Trivy. No push, no deploy. |
| **Staging** | `jenkins/Jenkinsfile.staging` | `staging` | all CI checks → push `staging-*` images → deploy to `cryonix-staging` → end-to-end tests → load test + autoscaling → your decision (max 2 h) → delete everything in staging |
| **Production** | `jenkins/Jenkinsfile.production` | `main` | verify staging approval → re-scan images → promote (no rebuild) → production secrets → commit tags to `deploy/production` → Docker Hub clean-up → Slack "press Sync" |
| **Infrastructure** | `jenkins/Jenkinsfile.infra` | `main` when `infra/terraform/` changes, or by hand | Terraform fmt/validate/test → Trivy config scan → plan → your approval → apply. Actions: `apply`, `plan-only`, `power-on`, `power-off`, `destroy` |

All four start from the same GitHub webhook and run **only for pushes by `omen-DEADSEC`**.
The pipelines only decide the order; the work is done by the scripts in `jenkins/scripts/`,
which can be run and tested outside Jenkins.

## Release flow

```
feature/… ──PR──► develop ──PR──► qa ──PR──► staging ──PR (merge commit)──► main
   CI               CI             CI       Staging pipeline              Production pipeline
                                            └ you click "Testing done"    └ writes deploy/production
                                              → GitHub check                → you press Sync in Argo CD
                                                cryonix/staging = success     → PostSync smoke test
```

The production pipeline refuses to release unless `main` contains **exactly** the code of a
commit that has the `cryonix/staging = success` check, and it releases that commit's images
unchanged (same digest), so production runs exactly what you tested.

## Image tags (Docker Hub `kernelsystems/cryonix-images`, private)

| Tag | Made by | Kept |
|---|---|---|
| `staging-backend-<commit>` (also `-model-`, `-frontend-`) | staging pipeline | until released, or deleted if not approved; any older than 14 days are removed |
| `backend-<commit>` (also `model-`, `frontend-`) | production pipeline (copy of the staging tag) | newest 2 per service: the release + the previous one as backup |

## Set up once in Jenkins

Jenkins is installed and configured entirely from code by `infra/tools/setup.sh` (see
`infra/tools/README.md`): user **abdullah**, plugins, the four jobs with their GitHub webhook
trigger, SonarQube and Slack connections, global settings and these credentials, all filled from
`/opt/cryonix/jenkins.env` on the server:

| ID | Kind | Value |
|---|---|---|
| `github-webhook-token` | Secret text | generated; also in the GitHub webhook URL |
| `github-token` | Secret text | fine-grained token for `omen-DEADSEC/cryonix-web`: Contents, Commit statuses, Webhooks (read/write) |
| `dockerhub` | Username + password | `kernelsystems` + Docker Hub access token (Read, Write, Delete) |
| `sonarqube-token` | Secret text | created by setup.sh in SonarQube |
| `slack-token` | Secret text | Slack bot token (`xoxb-…`); the same token goes to Argo CD in the cluster bootstrap |
| `slack-budget-webhook` | Secret text | Slack incoming webhook URL for the budget alarm |
| `production-django-secret-key` | Secret text | generated |
| `production-postgres-password` | Secret text | generated |
| `k8s-jenkins-kubeconfig` | Secret file | `K8S_KUBECONFIG_B64` in `/opt/cryonix/jenkins.env`, filled in after `infra/scripts/cluster-bootstrap.sh` (do not add it by hand: Configuration as Code would remove it at the next restart) |

Global settings: `CRYONIX_APPROVER=abdullah`, `CRYONIX_STAGING_HOST`, `CRYONIX_ARGOCD_URL`,
`CRYONIX_TFSTATE_BUCKET` (also in `/opt/cryonix/jenkins.env`).

The GitHub webhook (push events → `http://<jenkins-ip>:8080/generic-webhook-trigger/invoke?token=…`)
is created and kept up to date by the server itself at every boot.

## Run a script by hand

```bash
bash jenkins/scripts/changed-services.sh <old-commit> <new-commit>
bash jenkins/scripts/validate-config.sh
bash jenkins/scripts/test-backend.sh            # needs Docker
```
