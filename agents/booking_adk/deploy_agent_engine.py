"""Create or update the Booking agent on Vertex AI Agent Engine.

Normally run by Cloud Build (cloudbuild.yaml). Prints the resource name the
coordinator needs as BOOKING_AGENT_ENGINE_RESOURCE.
"""

import os

import vertexai

from agents.booking_adk.a2a_agent import AGENT_NAME, build_a2a_agent

PROJECT = os.environ["GOOGLE_CLOUD_PROJECT"]
LOCATION = os.environ.get("GOOGLE_CLOUD_LOCATION", "europe-west4")
STAGING_BUCKET = os.environ.get("STAGING_BUCKET", f"gs://{PROJECT}-staging")
ENDPOINT = f"https://{LOCATION}-aiplatform.googleapis.com"

REQUIREMENTS = [
    "google-cloud-aiplatform[agent_engines,adk]>=1.156.0",
    "google-adk[a2a]>=2.14",
    "a2a-sdk>=1.3",
    "python-dotenv>=1.0",
]


def main() -> None:
    vertexai.init(project=PROJECT, location=LOCATION, staging_bucket=STAGING_BUCKET)
    client = vertexai.Client(
        project=PROJECT,
        location=LOCATION,
        http_options={"api_version": "v1beta1", "base_url": f"{ENDPOINT}/"},
    )

    config = {
        "display_name": AGENT_NAME,
        "description": "Contoso Booking agent (Google ADK) exposed over A2A.",
        "requirements": REQUIREMENTS,
        "extra_packages": ["agents/booking_adk"],
        "env_vars": {
            "GOOGLE_GENAI_USE_VERTEXAI": "TRUE",
            "GEMINI_MODEL": os.environ.get("GEMINI_MODEL", "gemini-3.5-flash"),
        },
        "http_options": {"base_url": ENDPOINT, "api_version": "v1beta1"},
        "staging_bucket": STAGING_BUCKET,
        # A2A tasks are kept in memory; one instance keeps message:send and tasks/{id} consistent.
        "min_instances": 1,
        "max_instances": 1,
    }

    existing = [
        engine for engine in client.agent_engines.list()
        if engine.api_resource.display_name == AGENT_NAME
    ]
    if existing:
        name = existing[0].api_resource.name
        print(f"Updating {name} ...")
        remote = client.agent_engines.update(name=name, agent=build_a2a_agent(), config=config)
    else:
        print("Creating a new Agent Engine instance ...")
        remote = client.agent_engines.create(agent=build_a2a_agent(), config=config)

    print(f"BOOKING_AGENT_ENGINE_RESOURCE={remote.api_resource.name}")


if __name__ == "__main__":
    main()
