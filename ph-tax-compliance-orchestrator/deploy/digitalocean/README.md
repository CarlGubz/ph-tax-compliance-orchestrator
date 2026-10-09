# Deploying to DigitalOcean (standby files)

Target: **DigitalOcean App Platform** (PaaS) running both the backend
and frontend as separate components from the same repo, built directly
from the Dockerfiles. Provisioned by the Terraform module at
`infra/terraform/modules/digitalocean` (`infra/terraform/envs/digitalocean`).

## Files

- `app.yaml` — App Platform application spec (used by both Terraform's
  `digitalocean_app` resource and `doctl apps create`).
- `github-actions-deploy.yml` — sample GitHub Actions workflow using
  `doctl` to trigger a new App Platform deployment.

## Manual deploy

```bash
# One-time: create the app from the spec
doctl apps create --spec deploy/digitalocean/app.yaml

# Subsequent deploys: update the spec (e.g. bump image tag / git ref) then
doctl apps update <app-id> --spec deploy/digitalocean/app.yaml

# Or, if App Platform is set to auto-deploy on push, just:
git push origin main
```

## Model provider on DigitalOcean

DigitalOcean has no managed LLM offering wired into this project, so use
`MODEL_PROVIDER=openai` (OpenAI API key as an encrypted App Platform
secret) or `MODEL_PROVIDER=local` pointed at a self-hosted
OpenAI-compatible endpoint running on a DO Droplet (e.g. Ollama or vLLM)
reachable over the DO private network (VPC).

## Frontend

`app.yaml` includes the frontend as a **static site** component built
straight from `frontend/public` — no separate hosting needed. App
Platform serves it on the same domain, with `/api/*` routed to the
backend component.
