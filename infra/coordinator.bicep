param location string
param tags object
param resourceToken string
param foundryProjectEndpoint string
param foundryModelDeploymentName string
param foundryPolicyAgentName string
param bookingAgentEngineResource string
param googleCloudLocation string
param gcpWifProvider string
param gcpWifEntraAudience string
@description('Client ID of the Entra app registration protecting the API. Leave empty to keep the endpoint public.')
param apiAuthClientId string = ''
@description('Client apps allowed to call the API. Defaults to the Azure CLI so `az account get-access-token` works.')
param apiAllowedClientIds array = ['04b07795-8ddb-461a-bbee-02f9e1bf7b46']

var acrPullRoleId = '7f951dda-4ed3-4680-a7ca-43fe172d538d'

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'log-${resourceToken}'
  location: location
  tags: tags
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}

resource appInsights 'Microsoft.Insights/components@2020-02-02' = {
  name: 'appi-${resourceToken}'
  location: location
  tags: tags
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logs.id
  }
}

resource registry 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: 'cr${resourceToken}'
  location: location
  tags: tags
  sku: { name: 'Basic' }
  properties: {
    adminUserEnabled: false
  }
}

// Used for ACR pulls, Foundry calls, and (federated) Agent Engine calls.
resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'id-coordinator-${resourceToken}'
  location: location
  tags: tags
}

resource acrPull 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(registry.id, identity.id, acrPullRoleId)
  scope: registry
  properties: {
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', acrPullRoleId)
  }
}

resource environment 'Microsoft.App/managedEnvironments@2024-03-01' = {
  name: 'cae-${resourceToken}'
  location: location
  tags: tags
  properties: {
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logs.properties.customerId
        sharedKey: logs.listKeys().primarySharedKey
      }
    }
  }
}

resource coordinator 'Microsoft.App/containerApps@2024-03-01' = {
  name: 'ca-coordinator-${resourceToken}'
  location: location
  tags: union(tags, { 'azd-service-name': 'coordinator' })
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: { '${identity.id}': {} }
  }
  dependsOn: [acrPull]
  properties: {
    managedEnvironmentId: environment.id
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        targetPort: 8000
        transport: 'auto'
      }
      registries: [
        {
          server: registry.properties.loginServer
          identity: identity.id
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'coordinator'
          // Placeholder until `azd deploy` pushes the real image.
          image: 'mcr.microsoft.com/azuredocs/containerapps-helloworld:latest'
          resources: { cpu: json('0.5'), memory: '1Gi' }
          env: [
            { name: 'AZURE_CLIENT_ID', value: identity.properties.clientId }
            { name: 'FOUNDRY_PROJECT_ENDPOINT', value: foundryProjectEndpoint }
            { name: 'FOUNDRY_MODEL_DEPLOYMENT_NAME', value: foundryModelDeploymentName }
            { name: 'FOUNDRY_POLICY_AGENT_NAME', value: foundryPolicyAgentName }
            { name: 'BOOKING_AGENT_ENGINE_RESOURCE', value: bookingAgentEngineResource }
            { name: 'GOOGLE_CLOUD_LOCATION', value: googleCloudLocation }
            { name: 'GCP_WIF_PROVIDER', value: gcpWifProvider }
            { name: 'GCP_WIF_ENTRA_AUDIENCE', value: gcpWifEntraAudience }
            { name: 'APPLICATIONINSIGHTS_CONNECTION_STRING', value: appInsights.properties.ConnectionString }
          ]
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 3
      }
    }
  }
}

// Bearer-token validation only (no login redirect): callers without a valid Entra token get 401.
resource auth 'Microsoft.App/containerApps/authConfigs@2024-03-01' = if (!empty(apiAuthClientId)) {
  parent: coordinator
  name: 'current'
  properties: {
    platform: { enabled: true }
    globalValidation: {
      unauthenticatedClientAction: 'Return401'
    }
    identityProviders: {
      azureActiveDirectory: {
        enabled: true
        registration: {
          clientId: apiAuthClientId
          openIdIssuer: 'https://login.microsoftonline.com/${tenant().tenantId}/v2.0'
        }
        validation: {
          allowedAudiences: [
            apiAuthClientId
            'api://${apiAuthClientId}'
          ]
          defaultAuthorizationPolicy: {
            allowedApplications: apiAllowedClientIds
          }
        }
      }
    }
  }
}

output registryLoginServer string = registry.properties.loginServer
output identityPrincipalId string = identity.properties.principalId
output url string = 'https://${coordinator.properties.configuration.ingress.fqdn}'
