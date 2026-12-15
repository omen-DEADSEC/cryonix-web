# Terraform state settings (the bucket name comes from Jenkins: CRYONIX_TFSTATE_BUCKET)
key          = "cryonix/production.tfstate"
region       = "ap-south-1"
encrypt      = true
use_lockfile = true
