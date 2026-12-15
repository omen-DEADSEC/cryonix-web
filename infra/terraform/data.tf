# Things that exist before Terraform runs, created by hand in the console or by AWS itself.

data "aws_caller_identity" "current" {}

# AWS's default network, where the Jenkins server lives
data "aws_vpc" "default" {
  default = true
}

data "aws_route_table" "default_main" {
  vpc_id = data.aws_vpc.default.id
  filter {
    name   = "association.main"
    values = ["true"]
  }
}

# The Jenkins/SonarQube server (running or stopped)
data "aws_instance" "tools" {
  filter {
    name   = "tag:Name"
    values = [var.tools_instance_name]
  }
  filter {
    name   = "instance-state-name"
    values = ["running", "stopped"]
  }
}

# Ubuntu 24.04 LTS, x86_64 (c7i-flex and m7i-flex are Intel)
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical
  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }
  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }
}
