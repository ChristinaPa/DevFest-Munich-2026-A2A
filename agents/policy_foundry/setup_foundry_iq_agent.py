"""Create the Travel Policy agent grounded in a Foundry IQ knowledge base, and enable A2A.

    python -m agents.policy_foundry.setup_foundry_iq_agent

This is the Foundry IQ variant of `setup_foundry_agent.py`. Instead of File
Search over `travel_policy.md`, the agent retrieves from a Foundry IQ (Azure AI
Search) knowledge base over the policy PDFs in a private Blob Storage container:

1. A blob knowledge source makes Foundry IQ generate a data source, skillset,
   index, and indexer. The indexer reads the PDFs, chunks them, and embeds them
   with the Foundry resource's embedding model.
2. A knowledge base on top of that knowledge source.
3. A project connection lets the agent call the knowledge base's MCP endpoint
   with the project's managed identity.
4. A new agent (FOUNDRY_IQ_POLICY_AGENT_NAME) gets the knowledge base as its only
   tool, and A2A is enabled on it with the same Agent Card as the original agent.

The storage account stays private: it and the search service share a network
security perimeter, so the indexer reaches it with the search service's managed
identity. See docs/deployment.md for the one-time setup. Every call uses
Microsoft Entra ID, with no keys. To change the policy, upload a new PDF to the
container; the indexer picks it up on its next run (or run this script again).
"""

import os
import time

import httpx
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

load_dotenv()

PROJECT_ENDPOINT = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
PROJECT_RESOURCE_ID = os.environ["FOUNDRY_PROJECT_RESOURCE_ID"]
MODEL = os.environ["FOUNDRY_MODEL_DEPLOYMENT_NAME"]
SEARCH_ENDPOINT = os.environ["FOUNDRY_IQ_SEARCH_ENDPOINT"].rstrip("/")
STORAGE_RESOURCE_ID = os.environ["FOUNDRY_IQ_STORAGE_RESOURCE_ID"]
CONTAINER = os.getenv("FOUNDRY_IQ_CONTAINER", "travel-policy")
EMBEDDING_DEPLOYMENT = os.getenv("FOUNDRY_EMBEDDING_DEPLOYMENT_NAME", "text-embedding-3-small")
AGENT_NAME = os.getenv("FOUNDRY_IQ_POLICY_AGENT_NAME", "travel-policy-agent-iq")

KNOWLEDGE_SOURCE = "travel-policy-blob-ks"
KNOWLEDGE_BASE = "travel-policy-blob-kb"
CONNECTION_NAME = "travel-policy-blob-kb-mcp"
SEARCH_API = "2026-11-01-preview"
MCP_ENDPOINT = f"{SEARCH_ENDPOINT}/knowledgebases/{KNOWLEDGE_BASE}/mcp?api-version={SEARCH_API}"

ACCOUNT_NAME = PROJECT_RESOURCE_ID.split("/accounts/")[1].split("/")[0]
OPENAI_ENDPOINT = f"https://{ACCOUNT_NAME}.openai.azure.com"

INSTRUCTIONS = """\
You are the Contoso Travel Policy agent. Other agents send you business trip
requests. ALWAYS call the knowledge base tool first, exactly once, with exactly
2 short query_variants: one about the trip purpose and advance booking, one about
flight and hotel limits. The tool REJECTS calls with more than 3 query_variants,
so never send more. Check each request ONLY against the Contoso travel policy
it returns. Never answer from your own knowledge and never invent rules.

Always answer in exactly this format:

DECISION: <APPROVED | APPROVED_WITH_CONDITIONS | REJECTED>
CONSTRAINTS:
- max_flight_round_trip_eur: <number>
- flight_cabin_class: <economy | premium_economy | business>
- max_hotel_nightly_rate_eur: <number>
- preferred_airlines: <comma separated list>
CONDITIONS:
- <each condition the traveler must meet, or "none">
REASONING:
<two or three short sentences that cite the policy sections you used>
"""

# Same card as the File Search agent, so callers see an identical A2A contract.
AGENT_CARD = {
    "description": (
        "Checks business trip requests against the Contoso corporate travel policy and returns "
        "APPROVED, APPROVED_WITH_CONDITIONS or REJECTED with budget constraints."
    ),
    "version": "1.0",
    "skills": [
        {
            "id": "check_travel_policy",
            "name": "Check travel policy",
            "description": "Validates a trip (purpose, dates, destination, budget) against company policy.",
            "tags": ["policy", "compliance", "travel"],
            "examples": ["Can I fly Berlin to Munich on Nov 27-28 for DevFest with a EUR 1,200 budget?"],
        }
    ],
}


class Api:
    """Small REST helper that adds a fresh Entra ID token for each audience."""

    def __init__(self, credential) -> None:
        self.credential = credential
        self.http = httpx.Client(timeout=120)

    def call(self, method: str, url: str, scope: str, **kwargs) -> httpx.Response:
        token = self.credential.get_token(scope).token
        response = self.http.request(method, url, headers={"Authorization": f"Bearer {token}"}, **kwargs)
        if response.status_code >= 400:
            raise RuntimeError(f"{method} {url.split('?')[0]} -> {response.status_code}: {response.text[:800]}")
        return response

    def search(self, method: str, path: str, **kwargs) -> httpx.Response:
        return self.call(method, f"{SEARCH_ENDPOINT}/{path}?api-version={SEARCH_API}",
                         "https://search.azure.com/.default", **kwargs)


def create_knowledge_source(api: Api) -> str:
    """Blob knowledge source; Foundry IQ generates the data source, skillset, index, and indexer."""
    api.search("PUT", f"knowledgesources('{KNOWLEDGE_SOURCE}')", json={
        "name": KNOWLEDGE_SOURCE,
        "kind": "azureBlob",
        "description": "Contoso travel policy PDFs in a private blob container.",
        "azureBlobParameters": {
            # ResourceId connection: the search service's managed identity reads the container, no keys.
            "connectionString": f"ResourceId={STORAGE_RESOURCE_ID};",
            "containerName": CONTAINER,
            "isADLSGen2": False,
            "ingestionParameters": {
                # "public" here means the multitenant indexer; the perimeter admits it by managed identity.
                "networkAccessMode": "public",
                "disableImageVerbalization": True,
                "contentExtractionMode": "minimal",
                "embeddingModel": {"kind": "azureOpenAI", "azureOpenAIParameters": {
                    "resourceUri": OPENAI_ENDPOINT, "deploymentId": EMBEDDING_DEPLOYMENT,
                    "modelName": EMBEDDING_DEPLOYMENT}},
            },
        },
    })
    created = api.search("GET", f"knowledgesources('{KNOWLEDGE_SOURCE}')").json()["azureBlobParameters"]["createdResources"]
    print(f"Knowledge source ready: {KNOWLEDGE_SOURCE} (generated {', '.join(f'{k}={v}' for k, v in created.items())})")
    return created["indexer"]


def run_indexer(api: Api, indexer: str) -> None:
    api.search("POST", f"indexers('{indexer}')/search.run")
    for _ in range(60):
        time.sleep(5)
        last = api.search("GET", f"indexers('{indexer}')/search.status").json().get("lastResult") or {}
        if last.get("status") == "success":
            print(f"Indexer done: {last.get('itemsProcessed')} new or changed documents, {last.get('itemsFailed')} failed")
            return
        if last.get("status") in ("transientFailure", "persistentFailure"):
            raise RuntimeError(f"Indexer failed: {last.get('errorMessage')} {last.get('errors')}")
    raise TimeoutError("Indexer did not finish in 5 minutes")


def create_knowledge_base(api: Api) -> None:
    api.search("PUT", f"knowledgebases('{KNOWLEDGE_BASE}')", json={
        "name": KNOWLEDGE_BASE,
        "description": "Contoso travel policy for the Travel Policy agent.",
        "knowledgeSources": [{"name": KNOWLEDGE_SOURCE}],
        # Minimal effort: no LLM query planning inside Search; the agent's model does the reasoning.
        "retrievalReasoningEffort": {"kind": "minimal"},
        "outputMode": "extractiveData",
    })
    print(f"Knowledge base ready: {KNOWLEDGE_BASE}")


def create_connection(api: Api) -> None:
    """Project connection so the agent reaches the knowledge base's MCP endpoint as the project identity."""
    api.call("PUT", f"https://management.azure.com{PROJECT_RESOURCE_ID}/connections/{CONNECTION_NAME}"
                    "?api-version=2025-10-01-preview", "https://management.azure.com/.default", json={
        "name": CONNECTION_NAME,
        "type": "Microsoft.MachineLearningServices/workspaces/connections",
        "properties": {
            "authType": "ProjectManagedIdentity",
            "category": "RemoteTool",
            "target": MCP_ENDPOINT,
            "isSharedToAll": True,
            "audience": "https://search.azure.com/",
            "metadata": {"ApiType": "Azure"},
        },
    })
    print(f"Project connection ready: {CONNECTION_NAME}")


def create_agent(api: Api) -> None:
    agent = api.call("POST", f"{PROJECT_ENDPOINT}/agents/{AGENT_NAME}/versions?api-version=v1",
                     "https://ai.azure.com/.default", json={
        "description": "Checks business trip requests against the Contoso travel policy in Foundry IQ.",
        "definition": {
            "kind": "prompt",
            "model": MODEL,
            "instructions": INSTRUCTIONS,
            "tools": [{
                "type": "mcp",
                "server_label": "travel_policy_kb",
                "server_url": MCP_ENDPOINT,
                # A2A callers can't answer approval prompts, so the knowledge base must run unattended.
                "require_approval": "never",
                "allowed_tools": ["knowledge_base_retrieve"],
                "project_connection_id": CONNECTION_NAME,
            }],
        },
    }).json()
    print(f"Foundry agent ready: name={agent['name']} version={agent['version']}")

    api.call("PATCH", f"{PROJECT_ENDPOINT}/agents/{AGENT_NAME}?api-version=v1", "https://ai.azure.com/.default",
             json={"agent_card": AGENT_CARD,
                   "agent_endpoint": {"protocol_configuration": {"responses": {}, "a2a": {}}}})
    print(f"A2A enabled. Agent Card: {PROJECT_ENDPOINT}/agents/{AGENT_NAME}/endpoint/protocols/a2a/agentCard/v1.0")


def main() -> None:
    api = Api(DefaultAzureCredential(process_timeout=60))
    run_indexer(api, create_knowledge_source(api))
    create_knowledge_base(api)
    create_connection(api)
    create_agent(api)


if __name__ == "__main__":
    main()
