"""A2A client: fetch an agent's card, send it a message, wait for the task result.

Works against both Foundry (JSON-RPC) and Agent Engine (HTTP+JSON). Neither
streams, so non-final tasks are polled.
"""

import asyncio
import time

import httpx
from a2a.client import A2ACardResolver, ClientConfig, create_client
from a2a.client.errors import AgentCardResolutionError
from a2a.helpers import get_artifact_text, get_message_text, new_text_message
from a2a.types import AgentCard, GetTaskRequest, Role, SendMessageRequest, Task, TaskState
from a2a.utils import TransportProtocol
from google.protobuf.json_format import MessageToDict

from agents.coordinator_langgraph import trace

TERMINAL_FAILURES = {TaskState.TASK_STATE_FAILED, TaskState.TASK_STATE_REJECTED, TaskState.TASK_STATE_CANCELED}
TERMINAL_STATES = TERMINAL_FAILURES | {TaskState.TASK_STATE_COMPLETED}
POLL_INTERVAL_S = 0.5
POLL_TIMEOUT_S = 240
CARD_TTL_S = 600

_card_cache: dict[str, tuple[float, AgentCard]] = {}


async def discover_cached(card_url: str, auth: httpx.Auth, peer: str = "remote") -> AgentCard:
    """`discover`, but reuse a card fetched in the last CARD_TTL_S seconds."""
    hit = _card_cache.get(card_url)
    if hit and time.monotonic() - hit[0] < CARD_TTL_S:
        trace.event(peer, "coordinator", "response", f"Agent Card: {hit[1].name} (cached)", MessageToDict(hit[1]))
        return hit[1]
    card = await discover(card_url, auth, peer)
    _card_cache[card_url] = (time.monotonic(), card)
    return card


async def discover(card_url: str, auth: httpx.Auth, peer: str = "remote") -> AgentCard:
    """Fetch and parse a remote agent's card with the SDK's A2ACardResolver."""
    trace.event("coordinator", peer, "request", "GET Agent Card", {"url": card_url, "auth": str(auth)})
    async with httpx.AsyncClient(timeout=30, auth=auth) as http:
        # Each platform serves its card at its own URL, so pass the full URL instead of /.well-known/.
        resolver = A2ACardResolver(http, base_url=card_url, agent_card_path="")
        for attempt in range(1, 4):
            try:
                card = await resolver.get_agent_card(http_kwargs={"headers": {"A2A-Version": "1.0"}})
                break
            except AgentCardResolutionError as exc:
                transient = exc.status_code is None or exc.status_code >= 500
                if not transient or attempt == 3:
                    trace.event(peer, "coordinator", "error", "Agent Card failed", str(exc))
                    raise
                await asyncio.sleep(attempt)  # transient network or 5xx: back off and retry
    print(f"  [A2A] discovered '{card.name}' (skills: {', '.join(s.name for s in card.skills)})")
    trace.event(peer, "coordinator", "response", f"Agent Card: {card.name}", MessageToDict(card))
    return card


def _collect(task: Task, artifacts: dict[str, str]) -> None:
    for artifact in task.artifacts:
        artifacts[artifact.artifact_id] = get_artifact_text(artifact)


def _binding(card: AgentCard) -> str:
    bindings = [i.protocol_binding for i in card.supported_interfaces]
    chosen = next((b for b in (TransportProtocol.JSONRPC, TransportProtocol.HTTP_JSON) if b in bindings), "?")
    return getattr(chosen, "value", chosen)


async def ask(card: AgentCard, text: str, auth: httpx.Auth, peer: str = "remote") -> str:
    """Send one message and return the text of the resulting artifacts."""
    streaming = card.capabilities.streaming
    trace.event("coordinator", peer, "request", f"SendMessage ({_binding(card)})", text)
    async with httpx.AsyncClient(timeout=180, auth=auth, headers={"A2A-Version": "1.0"}) as http:
        client = await create_client(
            agent=card,
            client_config=ClientConfig(
                streaming=streaming,
                httpx_client=http,
                # Foundry offers JSON-RPC, Agent Engine offers HTTP+JSON (REST).
                supported_protocol_bindings=[TransportProtocol.JSONRPC, TransportProtocol.HTTP_JSON],
            ),
        )
        request = SendMessageRequest(message=new_text_message(text, role=Role.ROLE_USER))

        artifacts: dict[str, str] = {}
        task: Task | None = None
        async for event in client.send_message(request):
            if event.HasField("status_update"):
                status = event.status_update.status
                note = get_message_text(status.message) if status.HasField("message") else ""
                print(f"  [A2A] {card.name}: {TaskState.Name(status.state)} {note}".rstrip())
                if status.state in TERMINAL_FAILURES:
                    raise RuntimeError(f"{card.name} task ended with {TaskState.Name(status.state)}: {note}")
            elif event.HasField("artifact_update"):
                artifact = event.artifact_update.artifact
                chunk = get_artifact_text(artifact)
                # Artifacts can arrive in chunks; `append` tells us to concatenate.
                artifacts[artifact.artifact_id] = (
                    artifacts.get(artifact.artifact_id, "") + chunk if event.artifact_update.append else chunk
                )
            elif event.HasField("task"):
                task = event.task
                print(f"  [A2A] {card.name}: task {task.id} {TaskState.Name(task.status.state)}")
                trace.event(peer, "coordinator", "response",
                            f"Task {TaskState.Name(task.status.state).removeprefix('TASK_STATE_')}",
                            {"task_id": task.id, "context_id": task.context_id})
                _collect(task, artifacts)
            elif event.HasField("message"):
                # Some agents reply with a direct Message instead of a Task.
                artifacts["message"] = get_message_text(event.message)

        # Non-streaming agents (e.g. Agent Engine) may hand back a task that is still running.
        if task is not None and task.status.state not in TERMINAL_STATES:
            loop = asyncio.get_running_loop()
            deadline = loop.time() + POLL_TIMEOUT_S
            last_state = task.status.state
            polls = 0
            trace.event("coordinator", peer, "request", f"GetTask (poll every {POLL_INTERVAL_S}s)", {"task_id": task.id})
            while task.status.state not in TERMINAL_STATES:
                if loop.time() > deadline:
                    raise TimeoutError(f"{card.name} task {task.id} did not finish in {POLL_TIMEOUT_S}s")
                await asyncio.sleep(POLL_INTERVAL_S)
                task = await client.get_task(GetTaskRequest(id=task.id))
                polls += 1
                if task.status.state != last_state:
                    last_state = task.status.state
                    print(f"  [A2A] {card.name}: {TaskState.Name(last_state)}")
                    trace.event(peer, "coordinator", "response",
                                f"Task {TaskState.Name(last_state).removeprefix('TASK_STATE_')} (poll #{polls})",
                                {"task_id": task.id})
            _collect(task, artifacts)

        for artifact_id, artifact_text in artifacts.items():
            trace.event(peer, "coordinator", "artifact", "Artifact", artifact_text)

        if task is not None and task.status.state in TERMINAL_FAILURES:
            note = get_message_text(task.status.message) if task.status.HasField("message") else ""
            trace.event(peer, "coordinator", "error", f"Task {TaskState.Name(task.status.state)}", note)
            raise RuntimeError(f"{card.name} task ended with {TaskState.Name(task.status.state)}: {note}")

        await client.close()
    return "\n".join(artifacts.values()).strip()
