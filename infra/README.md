---
title: Infrastructure
description: Bicep templates that azd uses to deploy the Travel Coordinator to Azure Container Apps and grant it access to Microsoft Foundry
---

## 🏗️ Infrastructure

[Bicep](https://learn.microsoft.com/azure/azure-resource-manager/bicep/overview) for the Azure side of the demo. You don't run these files directly:
`azd up` (configured in [`azure.yaml`](../azure.yaml)) picks them up.

> [!NOTE]
> Only the coordinator is deployed from here. The [Foundry policy agent](https://learn.microsoft.com/azure/ai-foundry/agents/overview) is created
> by `agents/policy_foundry/setup_foundry_agent.py`, and the booking agent is
> deployed to Google Cloud by `agents/booking_adk/cloudbuild.yaml`.

| File                   | What it does                                                                                                                                                                                |
|------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `main.bicep`           | Entry point. Creates the resource group and calls the two modules below                                                                                                                     |
| `coordinator.bicep`    | Everything the coordinator needs (see the list below)                                                                                                                                       |
| `foundry-access.bicep` | Gives the coordinator's [managed identity](https://learn.microsoft.com/entra/identity/managed-identities-azure-resources/overview) the *Foundry User* role on your existing Foundry account |
| `main.parameters.json` | Maps `azd` environment values (`FOUNDRY_*`, `GOOGLE_*`, ...) to the Bicep parameters                                                                                                        |

`coordinator.bicep` creates:

* Log Analytics workspace and [Application Insights](https://learn.microsoft.com/azure/azure-monitor/app/app-insights-overview) for logs and traces
* Azure Container Registry for the coordinator image
* User-assigned managed identity, used for image pulls, Foundry calls, and the Google token exchange
* [Container Apps](https://learn.microsoft.com/azure/container-apps/overview) environment and the coordinator Container App
* Optional [Entra ID sign-in](https://learn.microsoft.com/azure/container-apps/authentication) on the Container App, when `API_AUTH_CLIENT_ID` is set

After deployment, `azd` stores these outputs in its environment:

* `COORDINATOR_URL`
* `COORDINATOR_IDENTITY_PRINCIPAL_ID`
* `AZURE_RESOURCE_GROUP`
* `AZURE_CONTAINER_REGISTRY_ENDPOINT`

No secrets are stored in any of these templates. Environment variables on the
Container App contain endpoints and IDs only.
