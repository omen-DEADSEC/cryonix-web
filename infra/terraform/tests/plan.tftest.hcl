# Offline tests of the Terraform plan with a simulated AWS provider (no AWS account needed).
# Run: terraform test   (the Jenkins infra pipeline runs them before every plan)

mock_provider "aws" {
  mock_data "aws_caller_identity" {
    defaults = { account_id = "123456789012" }
  }
  mock_data "aws_vpc" {
    defaults = { id = "vpc-default", cidr_block = "172.31.0.0/16" }
  }
  mock_data "aws_route_table" {
    defaults = { id = "rtb-default-main" }
  }
  mock_data "aws_instance" {
    defaults = { id = "i-tools", private_ip = "172.31.5.10" }
  }
  mock_data "aws_ami" {
    defaults = { id = "ami-0123456789abcdef0" }
  }
  mock_data "aws_iam_policy_document" {
    defaults = { json = "{\"Version\":\"2012-10-17\",\"Statement\":[]}" }
  }

  # The simulated provider invents random IDs; the real provider's checks need realistic ones
  mock_resource "aws_sns_topic" {
    defaults = { arn = "arn:aws:sns:ap-southeast-2:123456789012:cryonix-budget-alerts" }
  }
  mock_resource "aws_lb" {
    defaults = { arn = "arn:aws:elasticloadbalancing:ap-southeast-2:123456789012:loadbalancer/net/cryonix-ingress/0123456789abcdef" }
  }
  mock_resource "aws_lb_target_group" {
    defaults = { arn = "arn:aws:elasticloadbalancing:ap-southeast-2:123456789012:targetgroup/cryonix-ingress-http/0123456789abcdef" }
  }
  mock_resource "aws_launch_template" {
    defaults = { id = "lt-0123456789abcdef0", latest_version = 1 }
  }
  mock_resource "aws_iam_role" {
    defaults = { arn = "arn:aws:iam::123456789012:role/cryonix-mock" }
  }
  mock_resource "aws_s3_bucket" {
    defaults = { arn = "arn:aws:s3:::cryonix-backups-123456789012" }
  }
  mock_resource "aws_lambda_function" {
    defaults = { arn = "arn:aws:lambda:ap-southeast-2:123456789012:function:cryonix-budget-to-slack" }
  }
}

variables {
  slack_webhook_url = "https://hooks.slack.com/services/TEST/TEST/TEST"
}

run "powered_on" {
  command = apply # simulated: the mock provider creates nothing

  assert {
    condition     = length(aws_lb.ingress) == 1 && length(aws_lb_listener.http) == 1
    error_message = "The load balancer must exist while powered on"
  }
  assert {
    condition     = aws_ec2_instance_state.master.state == "running"
    error_message = "The master must be running while powered on"
  }
  assert {
    condition     = aws_autoscaling_group.workers.min_size == 1 && aws_autoscaling_group.workers.max_size == 3
    error_message = "Workers must scale between 1 and 3 while powered on"
  }
  assert {
    condition     = aws_instance.master.private_ip == "10.20.1.10" && aws_instance.master.instance_type == "c7i-flex.large"
    error_message = "Master must have its fixed IP and a Free-plan type"
  }
  assert {
    condition     = aws_subnet.public.availability_zone == "ap-southeast-2a" && aws_subnet.public.cidr_block == "10.20.1.0/24"
    error_message = "Cluster subnet must be in ap-southeast-2a"
  }
  assert {
    condition     = aws_route.default_to_cluster.route_table_id == "rtb-default-main" && aws_route.default_to_cluster.destination_cidr_block == "10.20.0.0/16"
    error_message = "The default VPC must route to the cluster through the peering"
  }
  assert {
    condition     = aws_route.cluster_to_default.destination_cidr_block == "172.31.0.0/16"
    error_message = "The cluster must route to the default VPC through the peering"
  }
  assert {
    condition     = aws_vpc_security_group_ingress_rule.nodes_api_from_jenkins.cidr_ipv4 == "172.31.5.10/32" && aws_vpc_security_group_ingress_rule.nodes_api_from_jenkins.from_port == 6443
    error_message = "Only the Jenkins server may reach the Kubernetes API"
  }
  assert {
    condition     = aws_vpc_security_group_ingress_rule.nodes_ssh["0.0.0.0/0"].from_port == 22
    error_message = "SSH must be open (key required)"
  }
  assert {
    condition     = aws_lb_target_group.ingress_http.port == 30080 && aws_lb_target_group.ingress_http.preserve_client_ip == "false"
    error_message = "Load balancer must forward to the Gateway NodePort"
  }
  assert {
    condition     = aws_budgets_budget.monthly.limit_amount == "10" && aws_budgets_budget.monthly.limit_unit == "USD"
    error_message = "Budget must be 10 USD per month"
  }
  assert {
    condition     = one(aws_budgets_budget.monthly.cost_types).include_credit == false
    error_message = "Budget must count usage before credits"
  }
  assert {
    condition     = length(aws_budgets_budget.monthly.notification) == 4
    error_message = "Budget must alert at 50%, 80%, 100% and the 100% forecast"
  }
  assert {
    condition     = aws_s3_bucket.backups.bucket == "cryonix-backups-123456789012" && aws_s3_bucket.backups.force_destroy == false
    error_message = "Backups bucket name or protection is wrong"
  }
  assert {
    condition = alltrue([
      for text in ["--disable traefik", "--disable servicelb", "INSTALL_K3S_CHANNEL=\"v1.36\"", "K3S_TOKEN=\"token-for-test\"", "--node-ip \"10.20.1.10\""] :
      strcontains(templatefile("./templates/k3s-server.sh.tftpl", { k3s_channel = var.k3s_channel, k3s_token = "token-for-test", master_private_ip = var.master_private_ip }), text)
    ])
    error_message = "Master start-up script must install k3s v1.36 without Traefik"
  }
  assert {
    condition     = aws_instance.master.metadata_options[0].http_tokens == "required"
    error_message = "Master must require IMDSv2"
  }
  assert {
    condition = alltrue([
      for text in ["K3S_URL=\"https://10.20.1.10:6443\"", "sh -s - agent", "provider-id=aws:///$AZ/$INSTANCE_ID"] :
      strcontains(templatefile("./templates/k3s-agent.sh.tftpl", { k3s_channel = var.k3s_channel, k3s_token = "token-for-test", master_private_ip = var.master_private_ip }), text)
    ])
    error_message = "Worker start-up script must join the master and set the provider ID"
  }
}

run "powered_off" {
  command = apply # simulated

  variables {
    power_on = false
  }

  assert {
    condition     = length(aws_lb.ingress) == 0 && length(aws_lb_listener.http) == 0
    error_message = "The load balancer must be removed while powered off"
  }
  assert {
    condition     = aws_ec2_instance_state.master.state == "stopped"
    error_message = "The master must be stopped while powered off"
  }
  assert {
    condition     = aws_autoscaling_group.workers.min_size == 0 && aws_autoscaling_group.workers.max_size == 0
    error_message = "Workers must scale to 0 while powered off"
  }
  assert {
    condition     = aws_eip.ingress.domain == "vpc"
    error_message = "The public IP must be kept while powered off"
  }
}

run "rejects_non_free_plan_type" {
  command = plan

  variables {
    worker_instance_type = "t3.medium"
  }

  expect_failures = [var.worker_instance_type]
}
