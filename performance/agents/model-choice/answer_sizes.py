#!/usr/bin/env python3
"""What the CLI's answers cost the agent, from Claude Code stream-json transcripts.

    python3 -I answer_sizes.py <run dir>... [--json sizes.json]

Each tool call's command is split on `memo <verb>` (or `<cli> <profile> <verb>` with --cli), and the size of its
result is counted for that verb. It also counts a `show` followed by a `notes show` of the same id, which means the
first answer did not hold what the agent needed.
"""

import argparse
import glob
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

VERB = re.compile(r"memo ((?:skill show|search (?:all|notes|mail|messages)|notes show|notes list|messages show|"
                  r"mail show|events list|search|show))")


def text_of(block):
    content = block.get("content")
    return content if isinstance(content, str) else " ".join(part.get("text", "") for part in content or [])


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    verbs = defaultdict(lambda: {"calls": 0, "chars": 0})
    sessions = result_chars = input_tokens = reopened = 0
    for run in args.runs:
        for path in glob.glob(str(run / "raw" / "*.stream.jsonl")):
            events = [json.loads(line) for line in open(path) if line.startswith("{")]
            asked, shown = {}, set()
            for event in events:
                if event["type"] == "assistant":
                    for block in event["message"]["content"]:
                        if block.get("type") == "tool_use":
                            command = block["input"].get("command", "")
                            asked[block["id"]] = VERB.findall(command) or ["(other)"]
                            for verb, ref in re.findall(r"memo (show|notes show) (\S+)", command):
                                if verb == "notes show" and ref in shown:
                                    reopened += 1
                                if verb == "show":
                                    shown.add(ref)
                elif event["type"] == "user" and isinstance(event["message"]["content"], list):
                    for block in event["message"]["content"]:
                        if block.get("type") == "tool_result" and block["tool_use_id"] in asked:
                            size = len(text_of(block))
                            result_chars += size
                            share = asked[block["tool_use_id"]]
                            for verb in share:
                                verbs[verb]["calls"] += 1
                                verbs[verb]["chars"] += size / len(share)
                elif event["type"] == "result":
                    usage = event.get("usage", {})
                    input_tokens += sum(usage.get(k, 0) for k in
                                        ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
            sessions += 1
    report = {"sessions": sessions, "result_chars_per_session": round(result_chars / sessions),
              "input_tokens_per_session": round(input_tokens / sessions), "show_then_notes_show": reopened,
              "verbs": {verb: {"calls": v["calls"], "chars": round(v["chars"]), "chars_per_call": round(v["chars"] / v["calls"])}
                        for verb, v in sorted(verbs.items(), key=lambda item: -item[1]["chars"])}}
    if args.json:
        args.json.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
