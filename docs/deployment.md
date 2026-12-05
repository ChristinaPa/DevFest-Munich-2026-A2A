---
title: Deployment and Credentials
description: How to deploy the three agents to Microsoft Foundry, Vertex AI Agent Engine, and Azure Container Apps, and how the keyless cross-cloud authentication works
---

## What runs where

| Component          | Platform                                                                                                      | Deployed with                                                                                           | Identity                                                                                                                                 |
|--------------------|---------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------|
| Policy agent       | [Microsoft Foundry Agent Service](https://learn.microsoft.com/azure/ai-foundry/agents/overview)               | `agents/policy_foundry/setup_foundry_agent.py`                                                          | Foundry agent identity                                                                                                                   |
| Booking agent      | [Vertex AI Agent Engine](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/agent-engine/overview)    | [Cloud Build](https://docs.cloud.google.com/build/docs/overview) (`agents/booking_adk/cloudbuild.yaml`) | Agent Engine service agent                                                                                                               |
| Coordinator        | [Azure Container Apps](https://learn.microsoft.com/azure/container-apps/overview)                             | `azd up` (`infra/`, `azure.yaml`)                                                                       | User-assigned [managed identity](https://learn.microsoft.com/entra/identity/managed-identities-azure-resources/overview)                 |

No API keys or service account key files are used anywhere.

## Prerequisites

* An Azure subscription with a Foundry project and a chat model deployment (for example `gpt-4.1-mini`)
* A Google Cloud project with a **paid** billing account. Free-trial accounts can't call current Gemini models on Vertex AI.
* Azure CLI, [Azure Developer CLI](https://learn.microsoft.com/azure/developer/azure-developer-cli/overview) (`azd`), Google Cloud CLI (`gcloud`), and Python 3.11+ with [uv](https://docs.astral.sh/uv/)

## 1. Policy agent on Microsoft Foundry

Sign in and set the Foundry values in `.env` (copy `.env.example`):

| Variable                        | Where to find it                                                               |
|---------------------------------|--------------------------------------------------------------------------------|
| `FOUNDRY_PROJECT_ENDPOINT`      | Foundry portal, your project, **Overview**, **Project endpoint**               |
| `FOUNDRY_MODEL_DEPLOYMENT_NAME` | Foundry portal, **Models + endpoints**, the deployment *name*                  |
| `FOUNDRY_POLICY_AGENT_NAME`     | Any name. The setup script creates the agent with this name.                   |

```bash
az login
uv run python -m agents.policy_foundry.setup_foundry_agent
```

The script indexes `travel_policy.md` into a vector store, creates a new version
of the Prompt agent with [File Search](https://learn.microsoft.com/azure/ai-foundry/agents/how-to/tools/file-search), and then enables Foundry's **native [A2A](https://a2a-protocol.org)
endpoint** with an [Agent Card](https://a2a-protocol.org/latest/topics/agent-discovery/). Foundry hosts the A2A server, so there is no
bridge code. The card is served at:

```text
{FOUNDRY_PROJECT_ENDPOINT}/agents/{agent-name}/endpoint/protocols/a2a/agentCard/v1.0
```

Your user needs **Foundry User** on the Foundry resource.

### Foundry IQ variant: policy PDF in Blob Storage

The live demo uses `setup_foundry_iq_agent.py` instead. The policy is a PDF in a
private Blob Storage container. A [Foundry IQ](https://learn.microsoft.com/azure/foundry/agents/how-to/foundry-iq-connect)
blob knowledge source generates a data source, skillset, index, and indexer in
[Azure AI Search](https://learn.microsoft.com/azure/search/search-what-is-azure-search),
and the agent queries the knowledge base over MCP. The A2A Agent Card is the same,
so the coordinator only needs `FOUNDRY_POLICY_AGENT_NAME=travel-policy-agent-iq`.

```text
travel_policy.pdf (Blob) → data source → indexer → index → knowledge base → MCP → policy agent
```

One-time setup (all identity-based, no keys):

1. Deploy an embedding model (for example `text-embedding-3-small`) on the Foundry resource.
2. Create an Azure AI Search service (Basic is enough) with a system-assigned managed identity.
3. Create a storage account with a container named `travel-policy`, and upload `agents/policy_foundry/travel_policy.pdf`.
4. If your organization forces storage accounts to be private, put the storage account
   and the search service in one [network security perimeter](https://learn.microsoft.com/azure/search/search-security-network-security-perimeter):
   storage in **Enforced** mode with public access `SecuredByPerimeter`, search in
   **Learning** mode so Foundry can still reach it. Add an inbound IP rule for the
   machine you upload from. The perimeter logs show the IP Azure sees, which can
   differ from your public IP behind a corporate network.
5. Assign roles:

   | Principal                     | Role                                                      | Scope            |
   |-------------------------------|-----------------------------------------------------------|------------------|
   | Search managed identity       | Storage Blob Data Reader                                  | Storage account  |
   | Search managed identity       | Cognitive Services OpenAI User                            | Foundry resource |
   | Foundry project identity      | Search Index Data Reader, Search Service Contributor      | Search service   |
   | You                           | Search Service Contributor, Search Index Data Contributor | Search service   |
   | You                           | Storage Blob Data Contributor                             | Storage account  |

6. Set the `FOUNDRY_IQ_*` variables from `.env.example`, then run:

   ```bash
   uv run python -m agents.policy_foundry.setup_foundry_iq_agent
   ```

To change the policy, upload a new PDF to the container and run the indexer
(portal or rerun the script). The agent instructions limit each knowledge base
call to two query variants, because `knowledge_base_retrieve` rejects calls
with more than three.

## 2. Booking agent on Vertex AI Agent Engine

One-time Google Cloud setup (replace the project ID):

```bash
PROJECT=<your-gcp-project-id>
REGION=europe-west4
gcloud auth login --update-adc
gcloud config set project $PROJECT
gcloud services enable aiplatform.googleapis.com cloudbuild.googleapis.com storage.googleapis.com \
  iam.googleapis.com iamcredentials.googleapis.com sts.googleapis.com
gcloud storage buckets create gs://$PROJECT-staging --location=$REGION --uniform-bucket-level-access

# Dedicated identity for the deployment pipeline
gcloud iam service-accounts create agent-deployer
for ROLE in roles/aiplatform.user roles/storage.admin roles/iam.serviceAccountUser roles/logging.logWriter; do
  gcloud projects add-iam-policy-binding $PROJECT \
    --member="serviceAccount:agent-deployer@$PROJECT.iam.gserviceaccount.com" --role=$ROLE
done
```

Deploy (creates the Agent Engine instance on the first run, updates it afterwards):

```bash
gcloud builds submit --config agents/booking_adk/cloudbuild.yaml --region $REGION .
```

Cloud Build runs `agents/booking_adk/deploy_agent_engine.py` inside Google
Cloud, so you don't need the Vertex AI SDK on your machine. The script wraps the
[ADK](https://google.github.io/adk-docs/) agent in an `A2aAgent` and deploys it. Find the resource name with:

```bash
gcloud ai reasoning-engines list --region $REGION
```

The value looks like `projects/<p>/locations/europe-west4/reasoningEngines/<id>`
and becomes `BOOKING_AGENT_ENGINE_RESOURCE`. Agent Engine serves the
authenticated Agent Card at `.../reasoningEngines/<id>/a2a/v1/card`.

> [!NOTE]
> Agent Engine runs in `europe-west4`, but the agent calls Gemini through the
> `global` endpoint (`GEMINI_LOCATION`), because that is where current Gemini
> models are served.

## 3. Workload Identity Federation (Azure to Google)

The coordinator must call Agent Engine without a Google key. The trust chain
works like this:

1. The Container App's managed identity requests an [Entra ID](https://learn.microsoft.com/entra/fundamentals/whatis) token for a dedicated app registration (audience `api://<app-id>`).
2. [Google STS](https://docs.cloud.google.com/iam/docs/reference/sts/rest) validates that token against a [Workload Identity](https://docs.cloud.google.com/iam/docs/workload-identity-federation) *provider* that trusts your Entra tenant.
3. STS returns a short-lived Google access token for the principal `principal://.../subject/<managed-identity-object-id>`.
4. That principal has `roles/aiplatform.user`, which allows it to call the Agent Engine A2A endpoint.

`agents/coordinator_langgraph/auth.py` implements the client side with
`google.auth.identity_pool.Credentials` and a subject-token supplier backed by
`ManagedIdentityCredential`.

One-time setup:

```bash
TENANT=$(az account show --query tenantId -o tsv)
APP_ID=$(az ad app create --display-name devfest-coordinator-gcp-wif --query appId -o tsv)
az ad app update --id $APP_ID --identifier-uris api://$APP_ID
az ad sp create --id $APP_ID

gcloud iam workload-identity-pools create azure-pool --location=global
gcloud iam workload-identity-pools providers create-oidc entra \
  --location=global --workload-identity-pool=azure-pool \
  --issuer-uri="https://sts.windows.net/$TENANT/" \
  --allowed-audiences="api://$APP_ID" \
  --attribute-mapping="google.subject=assertion.sub,attribute.tid=assertion.tid" \
  --attribute-condition="assertion.tid=='$TENANT'"
```

After `azd up` (next step) creates the managed identity, grant it access:

```bash
PROJECT_NUMBER=$(gcloud projects describe $PROJECT --format="value(projectNumber)")
MI=$(azd env get-value COORDINATOR_IDENTITY_PRINCIPAL_ID)
gcloud projects add-iam-policy-binding $PROJECT --role=roles/aiplatform.user \
  --member="principal://iam.googleapis.com/projects/$PROJECT_NUMBER/locations/global/workloadIdentityPools/azure-pool/subject/$MI"
```

IAM changes can take a minute or two to take effect.

## 4. Coordinator on Azure Container Apps

```bash
azd env new devfest-a2a --location swedencentral
azd env set FOUNDRY_ACCOUNT_NAME <foundry-account>
azd env set FOUNDRY_RESOURCE_GROUP <foundry-resource-group>
azd env set FOUNDRY_PROJECT_ENDPOINT <project-endpoint>
azd env set BOOKING_AGENT_ENGINE_RESOURCE projects/<p>/locations/europe-west4/reasoningEngines/<id>
azd env set GCP_WIF_PROVIDER projects/<project-number>/locations/global/workloadIdentityPools/azure-pool/providers/entra
azd env set GCP_WIF_ENTRA_AUDIENCE api://<app-id>
azd up
```

`infra/` provisions Log Analytics, [Application Insights](https://learn.microsoft.com/azure/azure-monitor/app/app-insights-overview), Azure Container
Registry, a user-assigned managed identity (AcrPull + **Foundry User** on the
Foundry account), a Container Apps environment, and the coordinator app. The
image is built remotely in ACR, so Docker isn't required locally.

Test it:

```bash
curl -X POST "$(azd env get-value COORDINATOR_URL)/trip" -H "Content-Type: application/json" \
  -d '{"request": "I am Christina from Berlin. Book DevFest Munich 2026, 2026-11-27 to 2026-11-29, budget EUR 1,200."}'
```

### Protect `/trip` with Entra ID (optional)

By default the `/trip` endpoint is public so the demo is easy to call. To
require an Entra ID bearer token with built-in
[Container Apps authentication](https://learn.microsoft.com/azure/container-apps/authentication),
use a separate app registration from the WIF one:

```bash
API_APP_ID=$(az ad app create --display-name devfest-coordinator-api --sign-in-audience AzureADMyOrg --query appId -o tsv)
az ad app update --id $API_APP_ID --identifier-uris api://$API_APP_ID
az ad sp create --id $API_APP_ID
azd env set API_AUTH_CLIENT_ID $API_APP_ID
azd up
```

Callers then send a token. Unauthenticated requests get `401`:

```bash
TOKEN=$(az account get-access-token --resource api://$API_APP_ID --query accessToken -o tsv)
curl -X POST "$(azd env get-value COORDINATOR_URL)/trip" -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" -d '{"request": "..."}'
```

Leave `API_AUTH_CLIENT_ID` unset to keep the endpoint public.

> [!NOTE]
> For `az account get-access-token` to work, the API app registration also needs:
> an exposed scope (for example `access`), the Azure CLI client
> (`04b07795-8ddb-461a-bbee-02f9e1bf7b46`) as a pre-authorized application, and
> `api.requestedAccessTokenVersion` set to `2` (matches the v2 issuer in
> `infra/coordinator.bicep`). Only the Azure CLI is allowed to call the API by
> default (`apiAllowedClientIds`); without that list, Easy Auth returns `403`.
> After changing the app registration, run `az login --scope api://$API_APP_ID/.default`.

## Running the coordinator locally

The local coordinator uses your own identities against the cloud agents:

```bash
az login
gcloud auth application-default login
uv run python -m agents.coordinator_langgraph.main
```

Set `GOOGLE_CLOUD_LOCATION` and `BOOKING_AGENT_ENGINE_RESOURCE` in `.env`, and
leave `GCP_WIF_*` empty. Your Google user needs `roles/aiplatform.user`.

## Troubleshooting

| Symptom                                                        | Fix                                                                                                  |
|----------------------------------------------------------------|------------------------------------------------------------------------------------------------------|
| `403` from the Agent Engine card URL in Azure                  | Check the `principal://...` binding uses the managed identity's **object (principal) ID**, and wait for IAM propagation |
| `Access requires an eligible paid billing account`             | Upgrade the Google billing account from Free Trial to paid                                           |
| `Publisher model ... not found`                                | Use a current model (`GEMINI_MODEL`) and keep `GEMINI_LOCATION=global`                               |
| `no compatible transports found`                               | The client must allow both `JSONRPC` (Foundry) and `HTTP+JSON` (Agent Engine) bindings               |
| `401` or `PermissionDenied` from Foundry                       | Assign **Foundry User** on the Foundry resource and check `az account show` is the right tenant     |
