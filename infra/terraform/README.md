# infra/terraform – AWS for Cryonix (region ap-southeast-2, Sydney)

```
                       Internet
                          │ HTTP :80
             ┌────────────▼────────────┐   fixed public IP (Elastic IP, kept while off)
             │ Network Load Balancer   │   exists only while powered on
             └────────────┬────────────┘
  cryonix-vpc 10.20.0.0/16 │ NodePort 30080 (NGINX Gateway Fabric)
  ┌────────────────────────┼──────────────────────────────┐
  │ subnet 10.20.1.0/24 (ap-southeast-2a)                 │
  │   k3s master 10.20.1.10  +  workers (Auto Scaling 1–3) │
  └────────────────────────┬──────────────────────────────┘
                           │ VPC peering (private)
  default VPC 172.31.0.0/16│
  ┌────────────────────────▼──────────────────────────────┐
  │ cryonix-tools: Jenkins + SonarQube (created by hand)  │──► Kubernetes API :6443
  └───────────────────────────────────────────────────────┘
  + S3 bucket for database backups, budget alarm → SNS → Lambda → Slack
```

| File | What |
|---|---|
| `network.tf` | Cluster VPC, public subnet, internet gateway (no NAT gateway), peering with the default VPC |
| `security.tf` | Firewalls: servers, load balancer |
| `iam.tf` | Role of the cluster servers (EBS disks, Cluster Autoscaler, backups) |
| `cluster.tf` | k3s master (fixed IP) and worker Auto Scaling Group; power switch |
| `templates/` | First-boot scripts that install k3s on master and workers |
| `loadbalancer.tf` | Fixed public IP, Network Load Balancer (only while on), target group |
| `storage.tf` | Private, encrypted S3 bucket for PostGIS backups (kept 30 days) |
| `budget.tf`, `lambda/` | $10/month budget (usage before credits) → Slack |
| `tests/` | Offline tests with a simulated AWS provider (`terraform test`) |

Everything runs from the Jenkins **infrastructure pipeline** (`jenkins/Jenkinsfile.infra`):
`apply`, `plan-only`, `power-on`, `power-off`, `destroy`. You approve every change.

## Switching on and off

1. AWS console → EC2 → start **cryonix-tools** (Jenkins).
2. Jenkins → *cryonix-infra* → Build with Parameters → `power-on` → approve.
3. Test or demo.
4. Jenkins → `power-off` → approve. (Master stops, workers go to 0, load balancer is removed;
   disks, data and the public IP stay.)
5. AWS console → stop **cryonix-tools**.

While switched off you still pay (from credits) for the fixed public IP (~$3.65/month) and the
disks (~$0.08 per GB-month). A Free-plan account is never charged real money.

---

## One-time setup in the AWS console (before the first pipeline run)

Region **Asia Pacific (Sydney) ap-southeast-2** (top-right of the console) for every step.

### 1. Key pair (for SSH)
EC2 → **Key pairs** → Create key pair → Name `cryonix-key` → RSA → `.pem` → Create.
Keep the downloaded file safe; it is the only way to SSH in.

### 2. Bucket for Terraform's state
S3 → **Create bucket**
- Name: `cryonix-tfstate-<your 12-digit account ID>` (account ID: top-right menu)
- Region: ap-southeast-2 · Block *all* public access: on · **Bucket Versioning: Enable**
- Default encryption: SSE-S3 → Create.

### 3. Role for the Jenkins server
IAM → **Roles** → Create role → *AWS service* → *EC2* → Next →
attach **PowerUserAccess** and **IAMFullAccess** → Name `cryonix-jenkins` → Create.
(Terraform needs to create networks, servers, roles and the budget. Together these two policies
are close to administrator rights; they can be narrowed once the setup is stable.)

### 4. Firewall for the Jenkins server
EC2 → **Security groups** → Create → Name `cryonix-tools`, VPC: the *default* VPC. Inbound rules:

| Type | Port | Source | Why |
|---|---|---|---|
| SSH | 22 | Anywhere-IPv4 | SSH with the key pair |
| Custom TCP | 8080 | Anywhere-IPv4 | Jenkins (login) and the GitHub webhook |
| Custom TCP | 9000 | Anywhere-IPv4 | SonarQube (login) |

### 5. The Jenkins server
EC2 → **Launch instance**
- Name: `cryonix-tools` (exactly; Terraform finds the server by this name)
- Image: **Ubuntu Server 24.04 LTS**, 64-bit (x86)
- Type: **m7i-flex.large** · Key pair: `cryonix-key`
- Network: default VPC, any subnet, **Auto-assign public IP: Enable**, security group `cryonix-tools`
- Storage: **30 GiB gp3**, encrypted
- Advanced details → IAM instance profile: `cryonix-jenkins` · Metadata version: **V2 only**
- Launch. No Elastic IP is needed: its public IP changes at each start, and the server updates the
  GitHub webhook itself.
- Then install Jenkins and SonarQube on it: `infra/tools/README.md`.

### 6. Slack webhook for the budget alarm
https://api.slack.com/apps → **Create New App** → From scratch → Name `Cryonix`, your workspace →
**Incoming Webhooks** → On → **Add New Webhook** → channel `#all-finalyearproject` → Allow →
copy the URL (`https://hooks.slack.com/services/...`). It goes into Jenkins as the credential
`slack-budget-webhook` in Step 5. (The same Slack app also gives Jenkins and Argo CD their bot
token in Step 5.)

Steps 1–6 are done once. Jenkins itself is installed on `cryonix-tools` in Step 5; the first
infrastructure pipeline run then creates everything else, and `infra/scripts/cluster-bootstrap.sh`
installs the cluster platform (see `infra/k8s/README.md`, "First-time setup order").

---

## Accepted findings of the security scan

| Finding | Why it is accepted |
|---|---|
| SSH (22) open to the internet | Your decision; login only with the key pair |
| HTTP (80) open to the internet | It is the public website (HTTPS once there is a domain) |
| Servers have public IPs; outbound to anywhere | No NAT gateway (it costs money every hour) |
| Metadata hop limit 2 | Pods (EBS driver, autoscaler) need their AWS role |
| No KMS keys, X-Ray, 1-year log retention, load balancer access logs | Each adds cost against the $10 budget |

These are marked with `#trivy:ignore` next to the rule, so the pipeline's Trivy stage passes.
