"""Which Bash sessions start with a bare `wcat search "<words>"`, and was it sent before the skill was read."""

import glob
import json
import re
import sys

BARE = re.compile(r"""\bwcat search\s+(?!all\b|notes\b|messages\b|mail\b|documents\b|people\b|--)['"]""")
PATTERN = sys.argv[1] if len(sys.argv) > 1 else "/var/tmp/wcat-lb1/runs/wcat-bash-*/raw/*.stream.jsonl"


def steps(path):
    order = []
    for line in open(path):
        if not line.strip():
            continue
        message = json.loads(line).get("message") or {}
        for block in message.get("content") if isinstance(message.get("content"), list) else []:
            if block.get("type") == "tool_use" and block["name"] == "Bash":
                order.append(("use", block["id"], block["input"].get("command", ""), message.get("id")))
            if block.get("type") == "tool_result":
                order.append(("result", block.get("tool_use_id"), None, None))
    return order


sessions, bare, same_turn, unread, per_run = 0, 0, 0, 0, {}
for path in sorted(glob.glob(PATTERN)):
    sessions += 1
    order = steps(path)
    searches = [s for s in order if s[0] == "use" and re.search(r"\bwcat search\b", s[2])]
    if not searches or not BARE.search(searches[0][2]):
        continue
    first, run = searches[0], path.split("/")[-3]
    bare += 1
    per_run[run] = per_run.get(run, 0) + 1
    skill = [s for s in order if s[0] == "use" and "skill show" in s[2]]
    if skill and skill[0][3] == first[3]:
        same_turn += 1
    if skill and not any(s[0] == "result" and s[1] == skill[0][1] for s in order[: order.index(first)]):
        unread += 1
print(json.dumps({"sessions": sessions, "first_search_bare": bare, "per_run": per_run,
                  "same_turn_as_skill_show": same_turn, "sent_before_skill_result": unread}))
