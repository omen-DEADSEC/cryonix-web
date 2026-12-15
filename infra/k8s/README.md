# infra/k8s – Kubernetes files (plain YAML + Kustomize, no Helm)

```
k8s/
├── base/                  shared by every environment
│   ├── postgis.yaml       PostgreSQL 18 + PostGIS, StatefulSet with an EBS disk
│   ├── redis.yaml         Celery queue
│   ├── backend.yaml       Django (gunicorn)          /api, /admin, /static
│   ├── model-service.yaml FastAPI, internal only
│   ├── frontend.yaml      React on nginx             /
│   ├── migrate-job.yaml   "manage.py migrate" before each release
│   ├── hpa.yaml           pod autoscaling on CPU
│   ├── ingress.yaml       one public address per environment
│   └── networkpolicies.yaml  only the backend may reach PostGIS, Redis and the model service
├── overlays/
│   ├── staging/           namespace cryonix-staging, deployed and deleted by Jenkins
│   └── production/        namespace cryonix-production, deployed by Argo CD (manual Sync)
├── cluster/               namespaces, staging size cap, Jenkins's limited access
└── argocd/                Argo CD project and application for production
```

## How a release flows

1. **Staging pipeline** (branch `staging`): Jenkins builds the images, pushes them as
   `staging-<commit>` tags, sets those tags in `overlays/staging` inside its workspace,
   creates the secrets, applies the overlay to `cryonix-staging`, runs the tests and finally
   deletes everything in the namespace.
2. **Production pipeline** (branch `main`): Jenkins promotes the tested images to
   `backend-<commit>`, `frontend-<commit>`, `model-<commit>`, writes those tags into
   `overlays/production/kustomization.yaml` and commits that to the `deploy/production` branch.
3. **Argo CD** shows the app as *OutOfSync*. You press **Sync**. Argo CD applies, in order:
   PostGIS and Redis (wave 0) → the migration job (wave 1) → backend, model service and
   frontend (wave 2) → the smoke-test job (PostSync). Results go to Slack.

## Values that are not in Git

| Secret (per namespace) | Keys | Created by |
|---|---|---|
| `cryonix-secrets` | `DJANGO_SECRET_KEY`, `POSTGRES_PASSWORD` | Jenkins, from its credential store |
| `dockerhub-credentials` | Docker Hub login (type `kubernetes.io/dockerconfigjson`) | Jenkins |

## Still to fill in (Step 4)

`DJANGO_PUBLIC_HOST` in both overlays still says `lb-ip-not-set`. Once the load balancer has its
fixed IP, it becomes `cryonix.<ip>.nip.io` (production) and `staging.<ip>.nip.io` (staging).
The ingress copies it automatically.

## Check the files

```bash
kubectl kustomize infra/k8s/overlays/staging
kubectl kustomize infra/k8s/overlays/production
```
Jenkins runs this check, plus a schema check with kubeconform, on every pipeline run.
