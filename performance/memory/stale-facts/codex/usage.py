"""Read the Codex subscription's usage limit: one tiny non-ephemeral call in the clean CODEX_HOME, then the
`rate_limits` of the `token_count` event in the session rollout it wrote. Prints one JSON line.

Usage: python3 usage.py [label]
"""

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CODEX = "/home/leemour/.cache/stale-facts/codex-cli/node_modules/.bin/codex"
CODEX_HOME = Path("/home/leemour/.cache/agent-tmp/stale-facts-codex-home")
USER_HOME = "/home/leemour/.cache/agent-tmp/stale-facts-codex-userhome"
NODE = "/home/leemour/.nvm/versions/node/v24.19.0/bin"
MODEL = "gpt-5.6-luna"


def main(label: str) -> None:
    started = time.time()
    with tempfile.TemporaryDirectory(dir="/home/leemour/.cache/agent-tmp") as empty:
        done = subprocess.run(
            [CODEX, "exec", "--sandbox", "read-only", "--skip-git-repo-check", "--json", "-m", MODEL,
             "-c", 'model_reasoning_effort="low"', "Reply with the word ok."],
            cwd=empty, env={"HOME": USER_HOME, "CODEX_HOME": str(CODEX_HOME), "PATH": f"{NODE}:/usr/bin:/bin"},
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=300, check=False,
        )
    thread = next((json.loads(line)["thread_id"] for line in done.stdout.splitlines()
                   if '"thread.started"' in line), None)
    rollout = next(iter(sorted(CODEX_HOME.glob(f"sessions/**/*{thread}.jsonl"))), None) if thread else None
    limits = None
    if rollout:
        for line in rollout.open():
            event = json.loads(line)
            payload = event.get("payload") or {}
            if payload.get("type") == "token_count" and payload.get("rate_limits"):
                limits = payload["rate_limits"]
    print(json.dumps({"label": label, "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"), "seconds": round(time.time() - started, 1),
                      "primary": (limits or {}).get("primary"), "secondary": (limits or {}).get("secondary"),
                      "plan": (limits or {}).get("plan_type")}))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
