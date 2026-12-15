# Role of every cluster server. Pods that need AWS (EBS disk driver, Cluster Autoscaler, the
# database backup job) use it through the instance metadata service; no keys are stored.

data "aws_iam_policy_document" "ec2_trust" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["ec2.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "nodes" {
  name               = "${var.project}-k3s-node"
  assume_role_policy = data.aws_iam_policy_document.ec2_trust.json
}

# Create, attach and delete EBS disks for PersistentVolumes (PostGIS)
resource "aws_iam_role_policy_attachment" "nodes_ebs_csi" {
  role       = aws_iam_role.nodes.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonEBSCSIDriverPolicy"
}

data "aws_iam_policy_document" "nodes_extra" {
  # Cluster Autoscaler: read the Auto Scaling Group and change its size within min/max
  statement {
    sid = "AutoscalerRead"
    actions = [
      "autoscaling:DescribeAutoScalingGroups",
      "autoscaling:DescribeAutoScalingInstances",
      "autoscaling:DescribeLaunchConfigurations",
      "autoscaling:DescribeScalingActivities",
      "autoscaling:DescribeTags",
      "ec2:DescribeImages",
      "ec2:DescribeInstanceTypes",
      "ec2:DescribeLaunchTemplateVersions",
      "ec2:GetInstanceTypesFromInstanceRequirements",
    ]
    resources = ["*"]
  }
  statement {
    sid       = "AutoscalerWrite"
    actions   = ["autoscaling:SetDesiredCapacity", "autoscaling:TerminateInstanceInAutoScalingGroup"]
    resources = ["*"]
    condition {
      test     = "StringEquals"
      variable = "aws:ResourceTag/k8s.io/cluster-autoscaler/enabled"
      values   = ["true"]
    }
  }
  # Nightly PostGIS backups
  statement {
    sid       = "Backups"
    actions   = ["s3:PutObject", "s3:GetObject", "s3:ListBucket"]
    resources = [aws_s3_bucket.backups.arn, "${aws_s3_bucket.backups.arn}/*"]
  }
}

resource "aws_iam_role_policy" "nodes_extra" {
  name   = "${var.project}-k3s-node-extra"
  role   = aws_iam_role.nodes.id
  policy = data.aws_iam_policy_document.nodes_extra.json
}

resource "aws_iam_instance_profile" "nodes" {
  name = "${var.project}-k3s-node"
  role = aws_iam_role.nodes.name
}
