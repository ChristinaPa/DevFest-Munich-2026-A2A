"""Run the coordinator locally against the deployed agents.

    python -m agents.coordinator_langgraph.main ["your own trip request"]

Needs `az login`, `gcloud auth application-default login`, and a filled-in .env.
"""

import asyncio
import sys

from dotenv import load_dotenv

load_dotenv()
# Windows consoles can't print "€" with the default encoding.
sys.stdout.reconfigure(encoding="utf-8")

from agents.coordinator_langgraph.graph import build_graph  # noqa: E402

DEFAULT_REQUEST = (
    "Hi, I'm Christina from the Berlin office. Please book me a trip to Munich for the "
    "Contoso Partner Summit, where I'm a speaker. I want to fly out on 2026-12-14 and "
    "come back on 2026-12-16. My budget is EUR 1,200."
)


async def main() -> None:
    request = " ".join(sys.argv[1:]) or DEFAULT_REQUEST
    print(f"Employee: {request}")

    result = await build_graph().ainvoke({"user_request": request})

    print("\n" + "=" * 70)
    print(result["final_answer"])


if __name__ == "__main__":
    asyncio.run(main())
