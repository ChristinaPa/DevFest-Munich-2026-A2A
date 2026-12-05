"""Record real runs of the deployed coordinator for the offline replay (demo/replay.html).

    python demo/record_demo.py                 # record all scenarios
    python demo/record_demo.py --only rejected # re-record one scenario
    python demo/record_demo.py --url https://<coordinator>
    python demo/record_demo.py --url http://localhost:8000  # coordinator running locally

The coordinator URL defaults to `azd env get-value COORDINATOR_URL`. If the deployed
coordinator requires Entra ID sign-in, set COORDINATOR_TOKEN to an access token for
its API app registration (see docs/deployment.md), or record against a local coordinator.
"""

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import httpx

OUTPUT = Path(__file__).parent / "recordings.js"
PREFIX = "window.RECORDINGS = "

SCENARIOS = [
    {
        "id": "approved",
        "title": "Approved: conference speaker trip",
        "request": (
            "Hi, I'm Alex from the Berlin office. Please book me a trip to Munich for the "
            "Contoso Partner Summit, where I'm a speaker. I want to fly out on 2026-12-14 and "
            "come back on 2026-12-16. My budget is EUR 1,200."
        ),
    },
    {
        "id": "conditions",
        "title": "Approved with conditions: short notice",
        "request": (
            "I'm Lukas from Vienna. I have a customer meeting in Munich and need to fly out on "
            "2026-12-02 and return on 2026-12-03. Budget EUR 800."
        ),
    },
    {
        "id": "rejected",
        "title": "Rejected: not a business purpose",
        "request": (
            "Hey, it's Max from Berlin. Book me business class to London on 2026-12-12, back "
            "2026-12-14, for my friend's bachelor party. Budget EUR 2,500."
        ),
    },
]


def coordinator_url() -> str:
    result = subprocess.run(["azd", "env", "get-value", "COORDINATOR_URL"],
                            capture_output=True, text=True, shell=sys.platform == "win32")
    if result.returncode != 0 or not result.stdout.strip():
        sys.exit("Couldn't read COORDINATOR_URL from azd. Pass --url.")
    return result.stdout.strip()


def record(url: str, scenario: dict) -> dict:
    print(f"> {scenario['title']}")
    token = os.getenv("COORDINATOR_TOKEN")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    with httpx.Client(timeout=300, headers=headers) as http:
        for attempt in (1, 2):
            response = http.post(f"{url}/trip", params={"trace": "true"}, json={"request": scenario["request"]})
            if response.status_code == 200:
                break
            print(f"  attempt {attempt}: HTTP {response.status_code}")
        response.raise_for_status()
    body = response.json()
    print(f"  {body['policy_decision']}, {len(body['trace'])} steps, {body['duration_ms'] / 1000:.1f}s")
    return {
        **scenario,
        "recorded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "policy_decision": body["policy_decision"],
        "final_answer": body["final_answer"],
        "duration_ms": body["duration_ms"],
        "trace": body["trace"],
    }


def load_existing() -> dict[str, dict]:
    if not OUTPUT.exists():
        return {}
    data = json.loads(OUTPUT.read_text(encoding="utf-8").removeprefix(PREFIX).rstrip().rstrip(";"))
    return {r["id"]: r for r in data}


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser()
    parser.add_argument("--url")
    parser.add_argument("--only", choices=[s["id"] for s in SCENARIOS])
    args = parser.parse_args()

    url = (args.url or coordinator_url()).rstrip("/")
    recordings = load_existing()
    for scenario in SCENARIOS:
        if not args.only or scenario["id"] == args.only:
            recordings[scenario["id"]] = record(url, scenario)

    ordered = [recordings[s["id"]] for s in SCENARIOS if s["id"] in recordings]
    OUTPUT.write_text(PREFIX + json.dumps(ordered, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
    print(f"Saved {OUTPUT.name}. Open demo/replay.html in a browser.")


if __name__ == "__main__":
    main()
