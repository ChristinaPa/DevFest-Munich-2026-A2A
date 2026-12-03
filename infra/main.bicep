targetScope = 'subscription'

@minLength(1)
@maxLength(64)
@description('azd environment name, used to name resources.')
param environmentName string

@description('Azure region for the coordinator.')
param location string

@description('Existing Microsoft Foundry account (AI Services) that hosts the Policy agent and the chat model.')
param foundryAccountName string

@description('Resource group of the existing Foundry account.')
param foundryResourceGroupName string

@description('Foundry project endpoint, e.g. https://<account>.services.ai.azure.com/api/projects/<project>.')
param foundryProjectEndpoint string

@description('Chat model deployment used by the coordinator.')
param foundryModelDeploymentName string = 'gpt-4.1-mini'

@description('Name of the Foundry Policy agent.')
param foundryPolicyAgentName string = 'travel-policy-agent'

@description('Agent Engine resource of the Booking agent: projects/<p>/locations/<l>/reasoningEngines/<id>.')
param bookingAgentEngineResource string

@description('Region of the Agent Engine instance.')
param googleCloudLocation string = 'europe-west4'

@description('Google Workload Identity Federation provider: projects/<number>/locations/global/workloadIdentityPools/<pool>/providers/<provider>.')
param gcpWifProvider string

@description('Entra application ID URI the managed identity requests a token for (accepted by the Google WIF provider).')
param gcpWifEntraAudience string

@description('Client ID of the Entra app registration that protects /trip. Leave empty to keep the endpoint public.')
param apiAuthClientId string = ''

var tags = { 'azd-env-name': environmentName }
var token = toLower(uniqueString(subscription().id, environmentName, location))

resource rg 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: 'rg-${environmentName}'
  location: location
  tags: tags
}

module coordinator 'coordinator.bicep' = {
  name: 'coordinator'
  scope: rg
  params: {
    location: location
    tags: tags
    resourceToken: token
    foundryProjectEndpoint: foundryProjectEndpoint
    foundryModelDeploymentName: foundryModelDeploymentName
    foundryPolicyAgentName: foundryPolicyAgentName
    bookingAgentEngineResource: bookingAgentEngineResource
    googleCloudLocation: googleCloudLocation
    gcpWifProvider: gcpWifProvider
    gcpWifEntraAudience: gcpWifEntraAudience
    apiAuthClientId: apiAuthClientId
  }
}

module foundryAccess 'foundry-access.bicep' = {
  name: 'foundry-access'
  scope: resourceGroup(foundryResourceGroupName)
  params: {
    foundryAccountName: foundryAccountName
    principalId: coordinator.outputs.identityPrincipalId
  }
}

output AZURE_CONTAINER_REGISTRY_ENDPOINT string = coordinator.outputs.registryLoginServer
output AZURE_RESOURCE_GROUP string = rg.name
output COORDINATOR_URL string = coordinator.outputs.url
output COORDINATOR_IDENTITY_PRINCIPAL_ID string = coordinator.outputs.identityPrincipalId
