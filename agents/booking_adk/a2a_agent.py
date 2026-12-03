"""Booking agent wrapped for Agent Engine's A2A template (A2aAgent)."""

from a2a import types as a2a_types
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.tasks import TaskUpdater
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types as genai_types

AGENT_NAME = "Contoso Booking Agent"
AGENT_DESCRIPTION = (
    "Finds flights and hotels for business trips that fit the budget and the "
    "travel-policy constraints it is given."
)

BOOKING_SKILL = a2a_types.AgentSkill(
    id="find_trip_options",
    name="Find trip options",
    description="Searches flights and hotels that respect cabin class, price caps and preferred airlines.",
    tags=["travel", "booking", "flights", "hotels"],
    examples=["Find BER-MUC economy flights on 2026-12-14/16 and a hotel under EUR 180 per night."],
    input_modes=["text/plain"],
    output_modes=["text/plain"],
)


class BookingAgentExecutor(AgentExecutor):
    def __init__(self) -> None:
        self.runner: Runner | None = None

    def _init_runner(self) -> Runner:
        if self.runner is None:
            # Lazy import: the Gemini client must be created inside the Agent Engine container.
            from agents.booking_adk.agent import root_agent

            self.runner = Runner(
                app_name=root_agent.name,
                agent=root_agent,
                session_service=InMemorySessionService(),
            )
        return self.runner

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        runner = self._init_runner()
        updater = TaskUpdater(event_queue, context.task_id, context.context_id)

        await event_queue.enqueue_event(
            a2a_types.Task(
                id=context.task_id,
                context_id=context.context_id,
                status=a2a_types.TaskStatus(state=a2a_types.TaskState.TASK_STATE_SUBMITTED),
                history=[context.message] if context.message else [],
            )
        )
        await updater.start_work()

        try:
            session = await runner.session_service.create_session(
                app_name=runner.app_name, user_id="a2a_caller"
            )
            message = genai_types.Content(
                role="user", parts=[genai_types.Part(text=context.get_user_input())]
            )
            answer = ""
            async for event in runner.run_async(
                session_id=session.id, user_id="a2a_caller", new_message=message
            ):
                if event.is_final_response() and event.content and event.content.parts:
                    answer = "".join(p.text for p in event.content.parts if p.text)

            if not answer:
                raise RuntimeError("The booking agent produced no answer.")

            await updater.add_artifact([a2a_types.Part(text=answer)], name="trip_options", last_chunk=True)
            await updater.complete()
        except Exception as exc:  # report failures as a FAILED A2A task
            await updater.update_status(
                a2a_types.TaskState.TASK_STATE_FAILED,
                message=updater.new_agent_message([a2a_types.Part(text=f"Booking agent error: {exc}")]),
            )

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        updater = TaskUpdater(event_queue, context.task_id or "", context.context_id or "")
        await updater.cancel()


def build_a2a_agent():
    """Create the `A2aAgent` that Agent Engine deploys."""
    from vertexai.agent_engines.templates.a2a import A2aAgent, create_agent_card

    card = create_agent_card(agent_name=AGENT_NAME, description=AGENT_DESCRIPTION, skills=[BOOKING_SKILL])
    return A2aAgent(agent_card=card, agent_executor_builder=BookingAgentExecutor, extended_agent_card=card)
