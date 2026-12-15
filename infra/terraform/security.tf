# ---------- Cluster servers (master + workers) ----------
resource "aws_security_group" "nodes" {
  name        = "${var.project}-k3s-nodes"
  description = "k3s master and workers"
  vpc_id      = aws_vpc.cluster.id
  tags        = { Name = "${var.project}-k3s-nodes" }
}

# Servers talk freely to each other (Kubernetes API, kubelet, flannel VXLAN, NodePorts)
resource "aws_vpc_security_group_ingress_rule" "nodes_internal" {
  security_group_id            = aws_security_group.nodes.id
  referenced_security_group_id = aws_security_group.nodes.id
  ip_protocol                  = "-1"
  description                  = "All traffic between cluster servers"
}

# Accepted risk (Abdullah's decision): SSH open to anywhere, login only with the key pair
#trivy:ignore:AVD-AWS-0107
resource "aws_vpc_security_group_ingress_rule" "nodes_ssh" {
  for_each          = toset(var.ssh_allowed_cidrs)
  security_group_id = aws_security_group.nodes.id
  cidr_ipv4         = each.value
  ip_protocol       = "tcp"
  from_port         = 22
  to_port           = 22
  description       = "SSH (key pair required)"
}

# Jenkins reaches the Kubernetes API over the peering connection only
resource "aws_vpc_security_group_ingress_rule" "nodes_api_from_jenkins" {
  security_group_id = aws_security_group.nodes.id
  cidr_ipv4         = "${data.aws_instance.tools.private_ip}/32"
  ip_protocol       = "tcp"
  from_port         = 6443
  to_port           = 6443
  description       = "Kubernetes API from the Jenkins server"
}

# Web traffic arrives only through the load balancer
resource "aws_vpc_security_group_ingress_rule" "nodes_http_from_lb" {
  security_group_id            = aws_security_group.nodes.id
  referenced_security_group_id = aws_security_group.lb.id
  ip_protocol                  = "tcp"
  from_port                    = var.gateway_http_nodeport
  to_port                      = var.gateway_http_nodeport
  description                  = "Gateway (NGINX Gateway Fabric) HTTP NodePort from the load balancer"
}

# Accepted risk: servers need outbound internet (no NAT gateway) for images, packages, AWS APIs
#trivy:ignore:AVD-AWS-0104
resource "aws_vpc_security_group_egress_rule" "nodes_all" {
  security_group_id = aws_security_group.nodes.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "-1"
  description       = "Outbound: image pulls, package installs, AWS APIs"
}

# ---------- Network Load Balancer ----------
resource "aws_security_group" "lb" {
  name        = "${var.project}-ingress-lb"
  description = "Public web entry point"
  vpc_id      = aws_vpc.cluster.id
  tags        = { Name = "${var.project}-ingress-lb" }
}

# Intended: the public website
#trivy:ignore:AVD-AWS-0107
resource "aws_vpc_security_group_ingress_rule" "lb_http" {
  security_group_id = aws_security_group.lb.id
  cidr_ipv4         = "0.0.0.0/0"
  ip_protocol       = "tcp"
  from_port         = 80
  to_port           = 80
  description       = "HTTP from anywhere"
}

resource "aws_vpc_security_group_egress_rule" "lb_to_nodes" {
  security_group_id            = aws_security_group.lb.id
  referenced_security_group_id = aws_security_group.nodes.id
  ip_protocol                  = "tcp"
  from_port                    = var.gateway_http_nodeport
  to_port                      = var.gateway_http_nodeport
  description                  = "To the Gateway on the cluster servers"
}
