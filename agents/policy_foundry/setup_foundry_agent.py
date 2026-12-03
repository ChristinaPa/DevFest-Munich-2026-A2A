"""Create (or update) the Travel Policy agent in Foundry and enable A2A on it.

    python -m agents.policy_foundry.setup_foundry_agent

Re-run after changing the instructions or the policy. Each run creates a new
agent version and reuses the vector store.
"""

import os
from pathlib import Path

import httpx
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import FileSearchTool, PromptAgentDefinition
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

load_dotenv()

PROJECT_ENDPOINT = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
MODEL = os.environ["FOUNDRY_MODEL_DEPLOYMENT_NAME"]
AGENT_NAME = os.getenv("FOUNDRY_POLICY_AGENT_NAME", "travel-policy-agent")
VECTOR_STORE_NAME = "contoso-travel-policy"
POLICY_FILE = Path(__file__).parent / "travel_policy.md"

INSTRUCTIONS = """\
You are the Contoso Travel Policy agent. Other agents send you business trip
requests. Check each request ONLY against the Contoso travel policy you can
search with the file search tool. Never invent rules.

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


def get_or_create_vector_store(openai) -> str:
    for store in openai.vector_stores.list():
        if store.name == VECTOR_STORE_NAME:
            print(f"Reusing vector store {store.id}")
            return store.id

    store = openai.vector_stores.create(name=VECTOR_STORE_NAME)
    with POLICY_FILE.open("rb") as f:
        openai.vector_stores.files.upload_and_poll(vector_store_id=store.id, file=f)
    print(f"Created vector store {store.id} and indexed {POLICY_FILE.name}")
    return store.id


def enable_a2a(credential) -> None:
    """Expose the agent over A2A (Foundry hosts the endpoint) and publish its Agent Card."""
    token = credential.get_token("https://ai.azure.com/.default").token
    response = httpx.patch(
        f"{PROJECT_ENDPOINT}/agents/{AGENT_NAME}",
        params={"api-version": "v1"},
        headers={"Authorization": f"Bearer {token}"},
        json={
            "agent_card": AGENT_CARD,
            "agent_endpoint": {"protocol_configuration": {"responses": {}, "a2a": {}}},
        },
        timeout=60,
    )
    response.raise_for_status()
    print(f"A2A enabled. Agent Card: {PROJECT_ENDPOINT}/agents/{AGENT_NAME}/endpoint/protocols/a2a/agentCard/v1.0")


def main() -> None:
    # process_timeout: give `az` more than the default 10 s to return a token
    credential = DefaultAzureCredential(process_timeout=60)
    project = AIProjectClient(endpoint=PROJECT_ENDPOINT, credential=credential)
    openai = project.get_openai_client()

    vector_store_id = get_or_create_vector_store(openai)

    agent = project.agents.create_version(
        agent_name=AGENT_NAME,
        definition=PromptAgentDefinition(
            model=MODEL,
            instructions=INSTRUCTIONS,
            tools=[FileSearchTool(vector_store_ids=[vector_store_id])],
        ),
        description="Checks business trip requests against the Contoso travel policy.",
    )
    print(f"Foundry agent ready: name={agent.name} version={agent.version}")
    enable_a2a(credential)


if __name__ == "__main__":
    main()
