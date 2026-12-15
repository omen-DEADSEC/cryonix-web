variable "project" {
  description = "Name used in every resource name and tag"
  type        = string
  default     = "cryonix"
}

variable "region" {
  description = "AWS region"
  type        = string
  default     = "ap-southeast-2" # Sydney
}

variable "availability_zone" {
  description = "The single zone the cluster lives in (EBS database disks can only attach inside their zone)"
  type        = string
  default     = "ap-southeast-2a"
}

# ---------- Power ----------
variable "power_on" {
  description = "true = cluster running. false = workers scaled to 0, master stopped, load balancer removed (disks, data and the public IP are kept). Set by the Jenkins infra pipeline."
  type        = bool
  default     = true
}

# ---------- Network ----------
variable "vpc_cidr" {
  description = "Address range of the cluster's own network (must not overlap the default VPC, 172.31.0.0/16)"
  type        = string
  default     = "10.20.0.0/16"
}

variable "subnet_cidr" {
  description = "Public subnet for the cluster servers and the load balancer"
  type        = string
  default     = "10.20.1.0/24"
}

variable "master_private_ip" {
  description = "Fixed private IP of the k3s master; workers and Jenkins connect to it"
  type        = string
  default     = "10.20.1.10"
}

variable "ssh_allowed_cidrs" {
  description = "Who may reach port 22. Login still needs the key pair."
  type        = list(string)
  default     = ["0.0.0.0/0"]
}

variable "ssh_key_name" {
  description = "Name of the EC2 key pair created by hand in the console"
  type        = string
  default     = "cryonix-key"
}

# ---------- Jenkins server (created by hand in the default VPC) ----------
variable "tools_instance_name" {
  description = "Name tag of the Jenkins/SonarQube server created in the console"
  type        = string
  default     = "cryonix-tools"
}

# ---------- Kubernetes (k3s) ----------
variable "k3s_channel" {
  description = "k3s release channel; a minor version keeps every server on the same Kubernetes version (1.36 is supported until 28 June 2027)"
  type        = string
  default     = "v1.36"
}

variable "master_instance_type" {
  description = "Free-plan x86 types only: t3.micro, t3.small, c7i-flex.large, m7i-flex.large"
  type        = string
  default     = "c7i-flex.large"

  validation {
    condition     = contains(["t3.micro", "t3.small", "c7i-flex.large", "m7i-flex.large"], var.master_instance_type)
    error_message = "Use a Free-plan x86 type: t3.micro, t3.small, c7i-flex.large or m7i-flex.large (t4g is ARM and cannot run this Ubuntu image)."
  }
}

variable "worker_instance_type" {
  description = "Free-plan types only (see master_instance_type)"
  type        = string
  default     = "c7i-flex.large"

  validation {
    condition     = contains(["t3.micro", "t3.small", "c7i-flex.large", "m7i-flex.large"], var.worker_instance_type)
    error_message = "Use a Free-plan x86 type: t3.micro, t3.small, c7i-flex.large or m7i-flex.large (t4g is ARM and cannot run this Ubuntu image)."
  }
}

variable "worker_min" {
  description = "Fewest workers while powered on"
  type        = number
  default     = 1
}

variable "worker_max" {
  description = "Most workers the Cluster Autoscaler may add"
  type        = number
  default     = 3
}

variable "root_volume_gb" {
  description = "System disk size of each cluster server. Disks are billed even while servers are stopped, so keep this small."
  type        = number
  default     = 20
}

variable "gateway_http_nodeport" {
  description = "NodePort of the NGINX Gateway Fabric HTTP listener (fixed in infra/k8s/platform/gateway)"
  type        = number
  default     = 30080
}

# ---------- Budget alarm ----------
variable "budget_limit_usd" {
  description = "Monthly usage (before credits) at which Slack is alerted; alerts at 50%, 80%, 100% and a 100% forecast"
  type        = number
  default     = 10
}

variable "slack_webhook_url" {
  description = "Slack incoming webhook for #all-finalyearproject (Jenkins credential slack-budget-webhook)"
  type        = string
  sensitive   = true
}
