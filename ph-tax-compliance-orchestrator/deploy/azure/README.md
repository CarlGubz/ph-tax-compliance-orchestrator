# Deploying to Azure (standby files)

Target: **Azure Container Apps** running the backend, with **Azure OpenAI**
as the model provider (recommended for Azure) and the frontend on
**Azure Static Web Apps** or a second Container App.

These files are provisioned by the Terraform module at
`infra/terraform/modules/azure` (see `infra/terraform/envs/azure`). This
folder holds the *application-level* deployment descriptors that
reference the infra Terraform creates.

## Files

- `containerapp.bicep` — optional Bicep alternative to Terraform for the
  Container App resource itself, useful if you want to compare IaC tools.
- `azure.yaml` — Azure Developer CLI (`azd`) service definition, so you
  can `azd up` straight from the repo once Terraform (or `azd provision`)
  has created the environment.
- `github-actions-deploy.yml` — sample CI/CD workflow: build → push to
  Azure Container Registry (ACR) → update the Container App revision.

## Manual deploy (after Terraform apply)

```bash
# 1. Build & push the backend image to the ACR Terraform created
az acr login --name <acrName>
docker build -f deploy/docker/Dockerfile.backend -t <acrName>.azurecr.io/ph-tax-backend:latest .
docker push <acrName>.azurecr.io/ph-tax-backend:latest

# 2. Point the Container App at the new image
az containerapp update \
  --name ph-tax-backend \
  --resource-group <resourceGroup> \
  --image <acrName>.azurecr.io/ph-tax-backend:latest

# 3. Configure the model provider to use Azure OpenAI + managed identity
az containerapp update \
  --name ph-tax-backend \
  --resource-group <resourceGroup> \
  --set-env-vars MODEL_PROVIDER=azure_openai \
                 AZURE_OPENAI_ENDPOINT=<endpoint> \
                 AZURE_OPENAI_DEPLOYMENT=<deploymentName>
```

The Container App is created with a **system-assigned managed identity**
granted the `Cognitive Services OpenAI User` role on the Azure OpenAI
resource (see the Terraform module), so no API key needs to be stored —
`chat_client.py` automatically falls back to `DefaultAzureCredential`
when `AZURE_OPENAI_API_KEY` is not set.

## Frontend

Deploy `frontend/public` as a static site:

```bash
az staticwebapp create \
  --name ph-tax-frontend \
  --resource-group <resourceGroup> \
  --source frontend/public \
  --location <region>
```

Then set the site's `api-base` (via the UI input, or hardcode in
`app.js`) to the Container App's public FQDN + `/api`.
