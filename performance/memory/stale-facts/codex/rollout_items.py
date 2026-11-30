"""List every item a Codex session rollout carries into the model: role, type and the first 80 characters.

Proof that a `codex exec` call in the clean CODEX_HOME sends only our instructions file and our prompt.
Usage: python3 rollout_items.py <rollout.jsonl>
"""

import json
import sys


def tool_names(tools, prefix=""):
    for tool in tools:
        yield f"{prefix}{tool.get('name') or tool.get('type')}"
        yield from tool_names(tool.get("tools") or [], f"{prefix}{tool.get('name')}.")


def main(path):
    for line in open(path):
        event = json.loads(line)
        kind, payload = event.get("type"), event.get("payload") or {}
        if kind == "session_meta":
            print(f"session_meta  base_instructions={json.dumps(payload.get('base_instructions', {}).get('text', ''))[:82]}")
        elif kind == "response_item":
            if payload.get("type") == "additional_tools":
                print(f"{payload.get('role')}  additional_tools  {', '.join(tool_names(payload.get('tools') or []))}")
                continue
            text = " | ".join(
                str(part.get("text") or "") for part in payload.get("content") or [] if isinstance(part, dict)
            )
            print(f"{payload.get('role')}  {payload.get('type')}  {text[:80]!r}")
        elif kind == "world_state":
            state = payload.get("state") or {}
            print(f"world_state  tools={sorted(state.get('top_level_tools') or {})} skills={state.get('skills')}"
                  f" host_skills={'yes' if state.get('host_skills') else 'no'} agents_md={state.get('agents_md')}")


if __name__ == "__main__":
    main(sys.argv[1])
