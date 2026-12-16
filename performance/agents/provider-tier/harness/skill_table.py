"""Per arm, over every finished full-run session: the wcat skill in the recorded skill index, loaded at all, and
loaded before the first wcat call (read-only).

A load is the skill tool on `wcat` (skill_view) or a shell read of the wcat SKILL.md. For Claude Code and Codex the
index is the CLI's own list (system prompt or rollout); for opencode and agy the adapters only record loaded skills,
so their index column is not independent evidence.
"""

import json
import os
from collections import defaultdict
from pathlib import Path

RUNS = Path(os.environ["WCATBENCH_R3_RUNS"]) / "1x"
SETS = ("heldout-1", "heldout-2", "heldout-3", "unans-1")


def loaded_at(calls: list[dict]) -> int | None:
    for n, call in enumerate(calls):
        command = str(call.get("command") or "")
        if (call.get("tool") == "skill_view" and "wcat" in command) or "skills/wcat/SKILL.md" in command:
            return n
    return None


def first_wcat(calls: list[dict]) -> int | None:
    for n, call in enumerate(calls):
        command = str(call.get("command") or "")
        if call.get("tool") == "terminal" and "wcat " in command and "SKILL.md" not in command:
            return n
    return None


rows: dict = defaultdict(lambda: [0, 0, 0, 0])
for name in SETS:
    for result in RUNS.glob(f"{name}/*-r[12]/sessions/trials/wcat-b/*/result.json"):
        if ".quota-" in result.parent.name:
            continue
        data = json.loads(result.read_text())
        if data.get("outcome") == "error":
            continue
        arm = result.parents[4].name.rsplit("-r", 1)[0]
        if arm.startswith("ctl-"):
            continue
        calls = data.get("per_call") or []
        load, first = loaded_at(calls), first_wcat(calls)
        row = rows[arm]
        row[0] += 1
        row[1] += "wcat" in (data.get("skills_index") or [])
        row[2] += load is not None
        row[3] += load is not None and (first is None or load < first)
print("| Arm | Sessions | wcat in recorded index | Loaded | Loaded before first wcat call |")
print("| --- | ---: | ---: | ---: | ---: |")
for arm in sorted(rows):
    n, listed, loaded, before = rows[arm]
    print(f"| {arm} | {n} | {listed} | {loaded} | {before} |")
