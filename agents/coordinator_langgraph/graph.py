"""Travel Coordinator (LangGraph).

    extract_trip -> check_policy --REJECTED--> compose_answer
                                 --otherwise--> find_options -> compose_answer
"""

import asyncio
import os
import re
from datetime import date
from typing import TypedDict

from azure.identity import get_bearer_token_provider
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from agents.coordinator_langgraph import trace
from agents.coordinator_langgraph.a2a_client import ask, discover_cached
from agents.coordinator_langgraph.auth import azure_credential, foundry_auth, google_auth

COGNITIVE_SCOPE = "https://cognitiveservices.azure.com/.default"


class TripRequest(BaseModel):
    traveler: str = Field(description="Employee name, or 'the employee' if unknown")
    origin_city: str
    destination_city: str
    departure_date: str = Field(description="ISO date YYYY-MM-DD")
    return_date: str = Field(description="ISO date YYYY-MM-DD")
    purpose: str
    budget_eur: int | None = Field(default=None, description="Total budget in EUR, if given")


class CoordinatorState(TypedDict, total=False):
    user_request: str
    trip: TripRequest
    policy_decision: str  # APPROVED | APPROVED_WITH_CONDITIONS | REJECTED
    policy_response: str  # full text returned by the Foundry agent
    booking_response: str  # full text returned by the ADK agent
    final_answer: str


def build_llm() -> ChatOpenAI:
    # Keyless: Entra ID token instead of an API key.
    resource_endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"].split("/api/projects")[0]
    token_provider = get_bearer_token_provider(azure_credential(), COGNITIVE_SCOPE)
    return ChatOpenAI(
        model=os.environ["FOUNDRY_MODEL_DEPLOYMENT_NAME"],
        base_url=f"{resource_endpoint}/openai/v1/",
        api_key=token_provider,
    )


def policy_card_url() -> str:
    project = os.environ["FOUNDRY_PROJECT_ENDPOINT"].rstrip("/")
    agent = os.getenv("FOUNDRY_POLICY_AGENT_NAME", "travel-policy-agent")
    return f"{project}/agents/{agent}/endpoint/protocols/a2a/agentCard/v1.0"


def booking_card_url() -> str:
    location = os.environ["GOOGLE_CLOUD_LOCATION"]
    engine = os.environ["BOOKING_AGENT_ENGINE_RESOURCE"]  # projects/<p>/locations/<l>/reasoningEngines/<id>
    return f"https://{location}-aiplatform.googleapis.com/v1beta1/{engine}/a2a/v1/card"


async def warm_up() -> None:
    """Fetch tokens and both Agent Cards ahead of the first request."""
    await asyncio.gather(
        asyncio.to_thread(azure_credential().get_token, COGNITIVE_SCOPE),
        discover_cached(policy_card_url(), foundry_auth(), peer="policy"),
        discover_cached(booking_card_url(), google_auth(), peer="booking"),
    )


def build_graph():
    llm = build_llm()
    policy_auth = foundry_auth()
    booking_auth = google_auth()

    async def extract_trip(state: CoordinatorState) -> CoordinatorState:
        print("\n[1/4] Coordinator (LangGraph): extracting trip details with its own LLM")
        trace.event("coordinator", None, "node", "Node extract_trip: LLM structured output (Foundry model)")
        trip = await llm.with_structured_output(TripRequest).ainvoke(
            f"Today is {date.today().isoformat()}. Extract the business trip details from:\n"
            f"{state['user_request']}"
        )
        print(f"  {trip.model_dump()}")
        trace.event("coordinator", None, "state", "TripRequest extracted", trip.model_dump())
        return {"trip": trip}

    async def check_policy(state: CoordinatorState) -> CoordinatorState:
        print("\n[2/4] Coordinator -> Policy agent (Microsoft Foundry, native A2A endpoint)")
        trace.event("coordinator", None, "node", "Node check_policy: ask the Policy agent over A2A")
        card = await discover_cached(policy_card_url(), policy_auth, peer="policy")
        trip = state["trip"]
        # Date arithmetic is done in code, not left to the policy agent's LLM.
        notice_days = (date.fromisoformat(trip.departure_date) - date.today()).days
        answer = await ask(
            card,
            f"Request date: {date.today().isoformat()}\n"
            f"Days between request and departure: {notice_days}\n"
            f"Trip request: {trip.model_dump_json()}\n"
            "Is this trip allowed and under which constraints?",
            policy_auth,
            peer="policy",
        )
        match = re.search(r"DECISION:\W*(APPROVED_WITH_CONDITIONS|APPROVED|REJECTED)", answer)
        if not match:
            raise RuntimeError(f"Policy agent answer has no DECISION line:\n{answer}")
        decision = match.group(1)
        print(f"  decision = {decision}")
        return {"policy_decision": decision, "policy_response": answer}

    def route_after_policy(state: CoordinatorState) -> str:
        target = "compose_answer" if state["policy_decision"] == "REJECTED" else "find_options"
        trace.event("coordinator", None, "route",
                    f"Conditional edge: DECISION={state['policy_decision']} -> {target}")
        return target

    async def find_options(state: CoordinatorState) -> CoordinatorState:
        print("\n[3/4] Coordinator -> Booking agent (Google ADK on Vertex AI Agent Engine) over A2A")
        trace.event("coordinator", None, "node", "Node find_options: ask the Booking agent over A2A")
        card = await discover_cached(booking_card_url(), booking_auth, peer="booking")
        answer = await ask(
            card,
            f"Trip request: {state['trip'].model_dump_json()}\n\n"
            f"Travel policy result:\n{state['policy_response']}\n\n"
            "Find flights and a hotel that respect these constraints.",
            booking_auth,
            peer="booking",
        )
        return {"booking_response": answer}

    async def compose_answer(state: CoordinatorState) -> CoordinatorState:
        print("\n[4/4] Coordinator (LangGraph): composing the final answer")
        trace.event("coordinator", None, "node", "Node compose_answer: LLM writes the reply (Foundry model)")
        result = await llm.ainvoke(
            "You are a corporate travel assistant. Write a short, friendly reply to the employee.\n"
            "Include the policy decision and any conditions, then the recommended itinerary "
            "and total cost if available.\n\n"
            f"Employee request: {state['user_request']}\n\n"
            f"Policy agent answer:\n{state['policy_response']}\n\n"
            f"Booking agent answer:\n{state.get('booking_response', 'Not requested (trip rejected).')}"
        )
        return {"final_answer": result.content}

    graph = StateGraph(CoordinatorState)
    graph.add_node("extract_trip", extract_trip)
    graph.add_node("check_policy", check_policy)
    graph.add_node("find_options", find_options)
    graph.add_node("compose_answer", compose_answer)

    graph.add_edge(START, "extract_trip")
    graph.add_edge("extract_trip", "check_policy")
    graph.add_conditional_edges("check_policy", route_after_policy, ["find_options", "compose_answer"])
    graph.add_edge("find_options", "compose_answer")
    graph.add_edge("compose_answer", END)
    return graph.compile()
