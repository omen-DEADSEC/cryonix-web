output "public_ip" {
  description = "Fixed public IP of the load balancer (kept while powered off)"
  value       = aws_eip.ingress.public_ip
}

output "addresses" {
  description = "Web addresses (HTTP) once the platform is installed (Step 5)"
  value = {
    production = "http://cryonix.${aws_eip.ingress.public_ip}.nip.io"
    staging    = "http://staging.${aws_eip.ingress.public_ip}.nip.io"
    argocd     = "http://argocd.${aws_eip.ingress.public_ip}.nip.io"
    grafana    = "http://grafana.${aws_eip.ingress.public_ip}.nip.io"
  }
}

output "power_on" {
  value = var.power_on
}

output "master_private_ip" {
  description = "Kubernetes API for Jenkins: https://<this>:6443 (over the VPC peering)"
  value       = aws_instance.master.private_ip
}

output "master_public_ip" {
  description = "For SSH, as of this Terraform run (a new one is assigned at every power-on; see the EC2 console)"
  value       = aws_instance.master.public_ip
}

output "worker_group" {
  value = aws_autoscaling_group.workers.name
}

output "backups_bucket" {
  value = aws_s3_bucket.backups.bucket
}

output "load_balancer_dns" {
  value = var.power_on ? aws_lb.ingress[0].dns_name : null
}
