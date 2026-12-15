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

## Set up once in Jenkins (Step 5 automates most of this)

**Credentials** (Manage Jenkins → Credentials):

| ID | Kind | Value |
|---|---|---|
| `github-webhook-token` | Secret text | random string; also in the GitHub webhook URL |
| `github-token` | Secret text | fine-grained token for `omen-DEADSEC/cryonix-web`: Contents read/write, Commit statuses read/write |
| `dockerhub` | Username + password | `kernelsystems` + Docker Hub access token (Read, Write, Delete) |
| `k8s-jenkins-kubeconfig` | Secret file | kubeconfig of the `jenkins` service account (`infra/k8s/cluster/jenkins-access.yaml`) |
| `production-django-secret-key` | Secret text | long random string, never changes without reason |
| `production-postgres-password` | Secret text | production database password |
| `sonarqube-token` | Secret text | SonarQube token (used by the SonarQube server setting `sonarqube`) |
| `slack-token` | Secret text | Slack app bot token (`xoxb-…`) for `#all-finalyearproject`; the same token goes to Argo CD in the cluster bootstrap |
| `slack-budget-webhook` | Secret text | Slack incoming webhook URL for the budget alarm (`infra/terraform/README.md`, step 6) |

Staging gets fresh random secrets on every run, so it needs none.

**Global properties** (Manage Jenkins → System → Environment variables):
`CRYONIX_APPROVER` (your Jenkins username – the only one who can approve),
`CRYONIX_STAGING_HOST` (`staging.<load-balancer-ip>.nip.io`),
`CRYONIX_ARGOCD_URL` (`http://argocd.<load-balancer-ip>.nip.io`),
`CRYONIX_TFSTATE_BUCKET` (`cryonix-tfstate-<account-id>`).

**Plugins**: Pipeline, Git, Generic Webhook Trigger, Credentials Binding, SonarQube Scanner,
Slack Notification, JUnit, Timestamper, AnsiColor, Workspace Cleanup, Configuration as Code, Job DSL.

**Tools on the Jenkins server**: Docker (with buildx), git, jq, curl, openssl, kubectl, kustomize,
kubeconform, hadolint, shellcheck, gitleaks, trivy, k6, sonar-scanner, terraform, aws (AWS CLI).

**Jobs**: four pipeline jobs reading the files above from Git, branch `${ref}`, full clone
(the production pipeline needs history), no lightweight checkout.

**GitHub webhook** (repository → Settings → Webhooks): payload URL
`http://<jenkins-ip>:8080/generic-webhook-trigger/invoke?token=<github-webhook-token>`,
content type `application/json`, event "Just the push event".

## Run a script by hand

```bash
bash jenkins/scripts/changed-services.sh <old-commit> <new-commit>
bash jenkins/scripts/validate-config.sh
bash jenkins/scripts/test-backend.sh            # needs Docker
```
