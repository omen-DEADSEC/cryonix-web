# The cluster's own network: one public subnet in one zone, an internet gateway, no NAT gateway
# (a NAT gateway is billed every hour, even when idle). Servers get public IPs for outbound
# traffic; security groups decide what may come in.

resource "aws_vpc" "cluster" {
  cidr_block           = var.vpc_cidr
  enable_dns_support   = true
  enable_dns_hostnames = true
  tags                 = { Name = "${var.project}-vpc" }
}

# The VPC's built-in default security group: no rules at all, so nothing can rely on it by accident
resource "aws_default_security_group" "cluster" {
  vpc_id = aws_vpc.cluster.id
  tags   = { Name = "${var.project}-default-unused" }
}

resource "aws_internet_gateway" "cluster" {
  vpc_id = aws_vpc.cluster.id
  tags   = { Name = "${var.project}-igw" }
}

resource "aws_subnet" "public" {
  vpc_id                  = aws_vpc.cluster.id
  cidr_block              = var.subnet_cidr
  availability_zone       = var.availability_zone
  map_public_ip_on_launch = true
  tags                    = { Name = "${var.project}-public-${var.availability_zone}" }
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.cluster.id
  tags   = { Name = "${var.project}-public" }
}

resource "aws_route" "internet" {
  route_table_id         = aws_route_table.public.id
  destination_cidr_block = "0.0.0.0/0"
  gateway_id             = aws_internet_gateway.cluster.id
}

resource "aws_route_table_association" "public" {
  subnet_id      = aws_subnet.public.id
  route_table_id = aws_route_table.public.id
}

# ---------- Peering with the default VPC (Jenkins <-> Kubernetes API over private addresses) ----------
resource "aws_vpc_peering_connection" "tools" {
  vpc_id      = aws_vpc.cluster.id
  peer_vpc_id = data.aws_vpc.default.id
  auto_accept = true
  tags        = { Name = "${var.project}-cluster-to-default" }
}

resource "aws_route" "cluster_to_default" {
  route_table_id            = aws_route_table.public.id
  destination_cidr_block    = data.aws_vpc.default.cidr_block
  vpc_peering_connection_id = aws_vpc_peering_connection.tools.id
}

resource "aws_route" "default_to_cluster" {
  route_table_id            = data.aws_route_table.default_main.id
  destination_cidr_block    = aws_vpc.cluster.cidr_block
  vpc_peering_connection_id = aws_vpc_peering_connection.tools.id
}
