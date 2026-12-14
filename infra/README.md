# infra

Deployment files go here once the app works locally:

- `terraform/` – AWS resources (VPC, RDS PostgreSQL + PostGIS, S3, ECR, ECS or EC2)
- `jenkins/Jenkinsfile` – CI/CD pipeline (lint, test, build images, push to ECR, deploy)
- `nginx/` – reverse proxy config for serving React and forwarding `/api`

Nothing here is used for local development.
