# One fixed public IP for everything (cryonix.<ip>.nip.io, staging.<ip>.nip.io, argocd..., grafana...).
# The IP is kept while powered off, so the addresses never change. The Network Load Balancer
# itself exists only while powered on (it is billed by the hour).

resource "aws_eip" "ingress" {
  domain = "vpc"
  tags   = { Name = "${var.project}-ingress" }
}

resource "aws_lb_target_group" "ingress_http" {
  name                 = "${var.project}-ingress-http"
  port                 = var.ingress_http_nodeport
  protocol             = "TCP"
  target_type          = "instance"
  vpc_id               = aws_vpc.cluster.id
  deregistration_delay = 30
  # Servers see the load balancer as the sender, so only it needs to be allowed in
  preserve_client_ip = false

  health_check {
    protocol            = "TCP"
    port                = "traffic-port"
    interval            = 10
    healthy_threshold   = 2
    unhealthy_threshold = 2
  }
}

# The master serves the NodePort too, so the site works even with 0 workers
resource "aws_lb_target_group_attachment" "master_http" {
  target_group_arn = aws_lb_target_group.ingress_http.arn
  target_id        = aws_instance.master.id
  port             = var.ingress_http_nodeport
}

resource "aws_lb" "ingress" {
  count              = var.power_on ? 1 : 0
  name               = "${var.project}-ingress"
  load_balancer_type = "network"
  internal           = false
  security_groups    = [aws_security_group.lb.id]

  subnet_mapping {
    subnet_id     = aws_subnet.public.id
    allocation_id = aws_eip.ingress.id
  }

  tags = { Name = "${var.project}-ingress" }
}

resource "aws_lb_listener" "http" {
  count             = var.power_on ? 1 : 0
  load_balancer_arn = aws_lb.ingress[0].arn
  port              = 80
  protocol          = "TCP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.ingress_http.arn
  }
}
