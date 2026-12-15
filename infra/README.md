# infra

Everything needed to run Cryonix on AWS. Nothing here is used for local development.

| Folder | What | Status |
|---|---|---|
| `k8s/` | Kubernetes files (plain YAML + Kustomize): app, environments, cluster setup, Argo CD | Step 2 – done |
| `../Jenkinsfile`, `../jenkins/` | CI, staging, production and infrastructure pipelines | Step 3 – done |
| `terraform/` | AWS: network, servers, Auto Scaling Group, load balancer, S3, budget alarm | Step 4 |
| `scripts/` | Server setup: k3s, ingress-nginx, EBS driver, Cluster Autoscaler, Argo CD, monitoring, Jenkins, SonarQube | Step 5 |

The full plan and decisions are in the project notes (`devops-aws-plan.md`).
