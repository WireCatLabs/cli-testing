"""Proof for judge 2's exact call: the argv `judge.judge_codex` builds (model, effort, schema, sandbox, folders and
environment), run once without `--ephemeral` so Codex writes a rollout, then every item of that rollout.

Usage: uv run --with-editable <wcatbench> python codex/proof.py "<prompt>"
"""

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "judge"))
import judge  # noqa: E402

from rollout_items import main as list_items  # noqa: E402

captured: dict = {}
real_run = subprocess.run


def capture(argv, **kwargs):
    argv = [a for a in argv if a != "--ephemeral"]
    argv.insert(2, "--json")
    captured["argv"], captured["env"] = argv, kwargs["env"]
    captured["cwd_empty"] = not any(Path(kwargs["cwd"]).iterdir())
    captured["done"] = real_run(argv, **kwargs)
    return captured["done"]


judge.subprocess.run = capture
try:
    judge.judge_codex(sys.argv[1])
except ValueError:
    pass  # `--json` output is events, not the reply the judge parses
done = captured["done"]
thread = next(json.loads(line)["thread_id"] for line in done.stdout.splitlines() if '"thread.started"' in line)
usage = next((json.loads(line)["usage"] for line in done.stdout.splitlines() if '"turn.completed"' in line), {})
print("argv:", " ".join(a for a in captured["argv"][1:] if a != sys.argv[1]), "<prompt>")
print("env keys:", sorted(captured["env"]), " cwd empty:", captured["cwd_empty"])
print("input tokens:", usage.get("input_tokens"), " prompt characters:", len(sys.argv[1]))
rollout = next(iter(sorted(judge.CODEX_HOME.glob(f"sessions/**/*{thread}.jsonl"))))
print("rollout:", rollout)
list_items(rollout)
