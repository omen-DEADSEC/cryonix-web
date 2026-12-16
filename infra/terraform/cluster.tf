# k3s cluster: one master with a fixed private IP, and workers in an Auto Scaling Group that the
# Cluster Autoscaler resizes between worker_min and worker_max. power_on = false stops the master
# and scales the workers to 0; the master's disk (and the cluster state on it) is kept.

resource "random_password" "k3s_token" {
  length  = 48
  special = false
}

locals {
  power_state  = var.power_on ? "running" : "stopped"
  cluster_name = var.project
}

resource "aws_instance" "master" {
  ami                         = data.aws_ami.ubuntu.id
  instance_type               = var.master_instance_type
  subnet_id                   = aws_subnet.public.id
  private_ip                  = var.master_private_ip
  associate_public_ip_address = true
  ebs_optimized               = true
  key_name                    = var.ssh_key_name
  vpc_security_group_ids      = [aws_security_group.nodes.id]
  iam_instance_profile        = aws_iam_instance_profile.nodes.name

  user_data = templatefile("${path.module}/templates/k3s-server.sh.tftpl", {
    k3s_channel       = var.k3s_channel
    k3s_token         = random_password.k3s_token.result
    master_private_ip = var.master_private_ip
  })

  root_block_device {
    volume_type           = "gp3"
    volume_size           = var.root_volume_gb
    encrypted             = true
    delete_on_termination = true
  }

  # IMDSv2 only; 2 hops so pods (EBS driver, autoscaler) can reach their AWS role
  metadata_options {
    http_tokens                 = "required"
    http_put_response_hop_limit = 2
  }

  tags = {
    Name = "${var.project}-k3s-master"
    Role = "k3s-master"
  }

  lifecycle {
    # A newer Ubuntu image or an edited start-up script must never rebuild the running master
    ignore_changes = [ami, user_data]
  }
}

# Start or stop the master with the power switch
resource "aws_ec2_instance_state" "master" {
  instance_id = aws_instance.master.id
  state       = local.power_state
}

# ---------- Workers ----------
resource "aws_launch_template" "worker" {
  name_prefix   = "${var.project}-k3s-worker-"
  image_id      = data.aws_ami.ubuntu.id
  instance_type = var.worker_instance_type
  key_name      = var.ssh_key_name
  ebs_optimized = true

  iam_instance_profile {
    name = aws_iam_instance_profile.nodes.name
  }

  network_interfaces {
    associate_public_ip_address = true
    security_groups             = [aws_security_group.nodes.id]
    delete_on_termination       = true
  }

  block_device_mappings {
    device_name = "/dev/sda1"
    ebs {
      volume_type           = "gp3"
      volume_size           = var.root_volume_gb
      encrypted             = true
      delete_on_termination = true
    }
  }

  metadata_options {
    http_tokens                 = "required"
    http_put_response_hop_limit = 2
  }

  user_data = base64encode(templatefile("${path.module}/templates/k3s-agent.sh.tftpl", {
    k3s_channel       = var.k3s_channel
    k3s_token         = random_password.k3s_token.result
    master_private_ip = var.master_private_ip
  }))

  tag_specifications {
    resource_type = "instance"
    tags = {
      Name    = "${var.project}-k3s-worker"
      Role    = "k3s-worker"
      Project = var.project
    }
  }

  tag_specifications {
    resource_type = "volume"
    tags = {
      Name    = "${var.project}-k3s-worker"
      Project = var.project
    }
  }
}

resource "aws_autoscaling_group" "workers" {
  name                      = "${var.project}-k3s-workers"
  vpc_zone_identifier       = [aws_subnet.public.id]
  min_size                  = var.power_on ? var.worker_min : 0
  max_size                  = var.power_on ? var.worker_max : 0
  desired_capacity          = var.power_on ? var.worker_min : 0
  health_check_type         = "EC2"
  health_check_grace_period = 300
  default_cooldown          = 120
  target_group_arns         = [aws_lb_target_group.ingress_http.arn]

  launch_template {
    id      = aws_launch_template.worker.id
    version = aws_launch_template.worker.latest_version
  }

  # Workers must not start before the master they join
  depends_on = [aws_ec2_instance_state.master]

  # Tags the Cluster Autoscaler uses to find this group
  tag {
    key                 = "k8s.io/cluster-autoscaler/enabled"
    value               = "true"
    propagate_at_launch = false
  }
  tag {
    key                 = "k8s.io/cluster-autoscaler/${local.cluster_name}"
    value               = "owned"
    propagate_at_launch = false
  }

  lifecycle {
    # The Cluster Autoscaler changes the desired size; Terraform only sets the limits.
    # (Changing min/max moves the desired size inside the new limits automatically.)
    ignore_changes = [desired_capacity]
  }
}
