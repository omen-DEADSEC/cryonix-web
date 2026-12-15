# infra

Everything needed to run Cryonix on AWS. Nothing here is used for local development.

| Folder | What | Status |
|---|---|---|
| `k8s/` | Kubernetes files (plain YAML + Kustomize): app, environments, cluster setup, Argo CD | Step 2 – done |
| `../Jenkinsfile`, `../jenkins/` | CI, staging, production and infrastructure pipelines | Step 3 – done |
| `terraform/` | AWS: network, servers, Auto Scaling Group, load balancer, S3, budget alarm (+ one-time console checklist in its README) | Step 4 – done |
| `k8s/platform/`, `scripts/cluster-bootstrap.sh` | Cluster platform: NGINX Gateway Fabric, EBS driver, Cluster Autoscaler, Prometheus + Grafana, Argo CD | Step 5a – done |
| `tools/` | Jenkins + SonarQube on `cryonix-tools` (Docker Compose, Configuration as Code) | Step 5b – done |

The full plan and decisions are in the project notes (`devops-aws-plan.md`).
