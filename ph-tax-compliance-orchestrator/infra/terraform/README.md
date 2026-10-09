# Terraform — PH Tax Compliance Orchestrator

This directory is organized the way most real Terraform codebases are,
which is also the most useful way to *learn* it:

```
infra/terraform/
├── modules/            # reusable building blocks — one module per cloud
│   ├── azure/          #   Container Apps + ACR + (optional) Azure OpenAI + Static Web App
│   ├── aws/             #   ECS Fargate + ALB + ECR + Secrets Manager
│   └── digitalocean/    #   App Platform (service + static site)
└── envs/               # thin "root modules" that call a module with real values
    ├── azure/
    ├── aws/
    └── digitalocean/
```

**Modules never contain hardcoded environment values** — they take
`variables.tf` inputs and expose `outputs.tf`. **Envs are what you
actually `terraform apply`** — they pick one module, set `provider {}`,
and (optionally) configure remote state. This separation is what lets
the same Azure module represent `dev`, `staging`, and `prod` just by
having three `envs/azure-dev`, `envs/azure-staging`, etc. folders that
pass different variables.

## Prerequisites

- [Terraform](https://developer.hashicorp.com/terraform/downloads) >= 1.7
- Cloud CLI + credentials for whichever cloud you're targeting:
  - Azure: `az login` (Terraform's `azurerm` provider reads your az CLI session)
  - AWS: `aws configure` (or environment variables / SSO profile)
  - DigitalOcean: a personal access token, exported as `DIGITALOCEAN_TOKEN`
    (or passed via `-var do_token=...`)

## Usage (any cloud)

```bash
cd infra/terraform/envs/<azure|aws|digitalocean>
cp terraform.tfvars.example terraform.tfvars   # edit values
terraform init
terraform plan   -var-file=terraform.tfvars
terraform apply  -var-file=terraform.tfvars
```

`terraform apply` prints outputs (backend URL, ECR/ACR repo, etc.) —
those are exactly what `deploy/<cloud>/README.md` asks you to plug into
the manual `docker build && push` steps, since this Terraform code
provisions the *infrastructure*, not the application deployment itself
(that separation is intentional and is how most teams run things: infra
changes rarely and goes through Terraform + review; app deploys happen
many times a day and go through CI/CD).

## What each module provisions

| Cloud | Compute | Registry | Secrets | Frontend |
|---|---|---|---|---|
| Azure | Container Apps (Fargate-like serverless containers) with a system-assigned managed identity | Azure Container Registry | Azure OpenAI access via managed identity (no stored key) | Azure Static Web Apps |
| AWS | ECS on Fargate behind an Application Load Balancer | Elastic Container Registry | AWS Secrets Manager (`OPENAI_API_KEY`) | (see `deploy/aws/README.md` for S3 + CloudFront) |
| DigitalOcean | App Platform "service" component (PaaS, builds straight from your Dockerfile) | n/a (App Platform builds the image internally) | App Platform encrypted secret env vars | App Platform "static site" component |

## A note on cost & teardown

Every module here provisions **billable resources** the moment you run
`apply` (Container Apps, Fargate tasks, App Platform instances, Azure
OpenAI/ALB, etc.). When you're done experimenting:

```bash
terraform destroy -var-file=terraform.tfvars
```

Always run `terraform plan` before `apply` and read it — that habit is
worth more than any specific Terraform trick.

## Remote state

Each `envs/<cloud>/main.tf` has a commented-out `backend` block (Azure
Storage / S3 + DynamoDB / DigitalOcean Spaces) with the commands needed
to create the backing bucket/table. Local state (the default, a
`terraform.tfstate` file next to your code) is fine while you're
learning solo; switch to remote state as soon as more than one person
or CI system needs to run `apply`.

## Suggested learning path through this code

1. Read `modules/digitalocean/main.tf` first — it's the shortest,
   because App Platform is a PaaS and hides the most infrastructure.
2. Then `modules/azure/main.tf` — see how the Container App's
   `identity { type = "SystemAssigned" }` + `azurerm_role_assignment`
   replace an API key entirely.
3. Then `modules/aws/main.tf` — the most "raw" of the three: you
   provision the VPC, subnets, security groups, and load balancer
   yourself, which is exactly why it's the best one for understanding
   what a PaaS is normally doing for you behind the scenes.
