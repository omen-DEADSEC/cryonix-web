# infra/k8s – Kubernetes files (plain YAML + Kustomize, no Helm)

Cluster: k3s **v1.36** (Kubernetes 1.36, supported until 28 June 2027).

```
k8s/
├── base/                  the Cryonix app, shared by every environment
│   ├── postgis.yaml       PostgreSQL 18 + PostGIS, StatefulSet with an EBS disk
│   ├── redis.yaml         Celery queue
│   ├── backend.yaml       Django (gunicorn)          /api, /admin, /static
│   ├── model-service.yaml FastAPI, internal only
│   ├── frontend.yaml      React on nginx             /
│   ├── migrate-job.yaml   "manage.py migrate" before each release
│   ├── hpa.yaml           pod autoscaling on CPU
│   ├── httproute.yaml     the environment's web address (Gateway API)
│   └── networkpolicies.yaml  only the backend may reach PostGIS, Redis and the model service
├── overlays/
│   ├── staging/           namespace cryonix-staging, deployed and emptied by Jenkins
│   └── production/        namespace cryonix-production, deployed by Argo CD (manual Sync);
│                          database pinned to the master, nightly backup to S3, smoke test
├── cluster/               namespaces, staging size cap, Jenkins's limited access
├── platform/              what the app needs from the cluster (pinned upstream releases)
│   ├── gateway/           NGINX Gateway Fabric 2.9.2 + Gateway "cryonix" (NodePort 30080)
│   ├── storage/           AWS EBS CSI driver v1.70.0 + StorageClass ebs-gp3
│   ├── autoscaler/        Cluster Autoscaler v1.36.2
│   ├── monitoring/        kube-prometheus release-0.19 (Prometheus + Grafana), trimmed
│   └── argocd/            Argo CD v3.6.6 + Slack notifications
└── argocd/                Argo CD applications: cryonix-platform (branch main) and
                           cryonix-production (branch deploy/production), both manual Sync
```

Why the Gateway API: ingress-nginx was retired by the Kubernetes project in March 2026 (no more
security fixes). The Gateway API is its official successor; NGINX Gateway Fabric implements it.

## Web addresses (one load balancer, one fixed IP)

| Address | Goes to |
|---|---|
| `http://cryonix.<ip>.nip.io` | production app |
| `http://staging.<ip>.nip.io` | staging app (only while a staging run is up) |
| `http://argocd.<ip>.nip.io` | Argo CD |
| `http://grafana.<ip>.nip.io` | Grafana |

The files said `lb-ip-not-set` (and `account-id-not-set` for the backups bucket) until the first
Terraform apply. Fill them in once with
`bash infra/scripts/set-public-ip.sh <ip> <aws-account-id>` and merge that change.

## First-time setup order

0. Console checklist (`infra/terraform/README.md`) and the tools server (`infra/tools/README.md`).
1. Infrastructure pipeline in Jenkins: `apply` (creates network, servers, load balancer).
2. `infra/scripts/set-public-ip.sh` with the Terraform outputs → pull request → merge to main.
3. SSH to the master and run `infra/scripts/cluster-bootstrap.sh` (installs everything in
   `platform/`, Argo CD and the Argo CD applications; prints the Argo CD password and writes
   Jenkins's kubeconfig).
4. Put the kubeconfig (base64, one line) into `/opt/cryonix/jenkins.env` on the tools server as
   `K8S_KUBECONFIG_B64=…` and restart `cryonix-tools`; Jenkins then has the credential
   `k8s-jenkins-kubeconfig`.
5. Releases then flow: staging pipeline → merge to main → production pipeline → Sync in Argo CD.

## How a release flows

1. **Staging pipeline** (branch `staging`): Jenkins builds the images, pushes them as
   `staging-*` tags, applies `overlays/staging` to `cryonix-staging`, tests, then empties it.
2. **Production pipeline** (branch `main`): Jenkins promotes the tested images, writes their tags
   into `overlays/production/kustomization.yaml` and commits that to `deploy/production`.
3. **Argo CD** shows *cryonix-production* as OutOfSync. You press **Sync**: PostGIS and Redis
   (wave 0) → migration job (wave 1) → backend, model service, frontend (wave 2) → smoke test
   (PostSync). Results go to Slack.

## Values that are not in Git

| Secret | Where | Created by |
|---|---|---|
| `cryonix-secrets` (`DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD`) | each app namespace | Jenkins |
| `dockerhub-credentials` | each app namespace | Jenkins |
| `argocd-notifications-secret` (`slack-token`) | argocd | bootstrap script |

## Check the files

```bash
kubectl kustomize infra/k8s/overlays/production
bash jenkins/scripts/validate-config.sh     # what the pipelines run
```
