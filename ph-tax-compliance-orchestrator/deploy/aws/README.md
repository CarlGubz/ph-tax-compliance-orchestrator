# Deploying to AWS (standby files)

Target: **ECS Fargate** behind an **Application Load Balancer**, image
stored in **ECR**, secrets in **Secrets Manager**. Provisioned by the
Terraform module at `infra/terraform/modules/aws`
(`infra/terraform/envs/aws`).

Because Microsoft Agent Framework is model-provider agnostic, on AWS you
would typically run with `MODEL_PROVIDER=openai` (using an OpenAI API
key stored in Secrets Manager) or `MODEL_PROVIDER=local` pointed at a
self-hosted OpenAI-compatible endpoint (e.g. vLLM on a separate ECS
service or EC2 GPU instance) — Azure OpenAI managed-identity auth is
Azure-specific and not used here.

## Files

- `task-definition.json` — ECS Fargate task definition template (fill in
  the `<...>` placeholders emitted by `terraform output` after `apply`).
- `buildspec.yml` — AWS CodeBuild spec: build → push to ECR → render task
  definition → deploy to ECS (via CodeDeploy or `aws ecs update-service`).
- `github-actions-deploy.yml` — sample GitHub Actions equivalent.

## Manual deploy (after Terraform apply)

```bash
# 1. Authenticate & push the image
aws ecr get-login-password --region <region> | docker login --username AWS --password-stdin <accountId>.dkr.ecr.<region>.amazonaws.com
docker build -f deploy/docker/Dockerfile.backend -t ph-tax-backend .
docker tag ph-tax-backend:latest <accountId>.dkr.ecr.<region>.amazonaws.com/ph-tax-backend:latest
docker push <accountId>.dkr.ecr.<region>.amazonaws.com/ph-tax-backend:latest

# 2. Force a new deployment on the ECS service Terraform created
aws ecs update-service \
  --cluster ph-tax-cluster \
  --service ph-tax-backend-service \
  --force-new-deployment
```

The ALB DNS name (Terraform output `alb_dns_name`) is your public
backend URL — point the frontend's `api-base` field at
`http://<alb_dns_name>/api` (add HTTPS via ACM + the ALB listener for
production use).

## Frontend

Simplest path: upload `frontend/public/*` to an S3 bucket configured for
static website hosting, optionally fronted by CloudFront. A minimal
Terraform snippet for this is included as a commented block in
`infra/terraform/modules/aws/s3_frontend.tf.example`.
