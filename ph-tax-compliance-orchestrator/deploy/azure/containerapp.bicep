// Standby Bicep alternative to the Terraform Azure module, for reference /
// comparison while studying IaC. Not required if you use Terraform.
// Deploy: az deployment group create -g <rg> -f containerapp.bicep -p acrLoginServer=<...> ...

param location string = resourceGroup().location
param acrLoginServer string
param containerAppsEnvId string
param imageName string = 'ph-tax-backend:latest'
param azureOpenAiEndpoint string = ''
param azureOpenAiDeployment string = ''

resource backendApp 'Microsoft.App/containerApps@2024-03-01' = {
  name: 'ph-tax-backend'
  location: location
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    managedEnvironmentId: containerAppsEnvId
    configuration: {
      ingress: {
        external: true
        targetPort: 8000
      }
      registries: [
        {
          server: acrLoginServer
          identity: 'system'
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'backend'
          image: '${acrLoginServer}/${imageName}'
          env: [
            { name: 'MODEL_PROVIDER', value: 'azure_openai' }
            { name: 'AZURE_OPENAI_ENDPOINT', value: azureOpenAiEndpoint }
            { name: 'AZURE_OPENAI_DEPLOYMENT', value: azureOpenAiDeployment }
            { name: 'ENVIRONMENT', value: 'azure' }
          ]
          resources: {
            cpu: json('0.5')
            memory: '1.0Gi'
          }
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 3
      }
    }
  }
}

output backendFqdn string = backendApp.properties.configuration.ingress.fqdn
