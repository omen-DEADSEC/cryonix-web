terraform {
  # 1.10+ for S3 state locking without DynamoDB (use_lockfile)
  required_version = ">= 1.10"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.6"
    }
  }

  # State lives in the S3 bucket created by hand (see README). The bucket name is passed by the
  # Jenkins pipeline: terraform init -backend-config=backend.hcl -backend-config="bucket=..."
  backend "s3" {}
}

provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Project   = var.project
      ManagedBy = "terraform"
      Repo      = "omen-DEADSEC/cryonix-web"
    }
  }
}
