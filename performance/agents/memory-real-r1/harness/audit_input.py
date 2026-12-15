"""Question audit (2026-12-15): the evidence per question, with no agent verdicts or judge results.

  wcatbench/.venv/bin/python -I audit_input.py   → audit/input/<qid>.md, one file per keyed question

Each file: the set, the question text, the key as the judges see it (key note and key messages), and the candidates:
the pinned build's `search all --compact` page for the question text on the bench store copy (`base65-page`).
"""
import json
import re
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "audit" / "input"
KEYS = ROOT / (sys.argv[1] if len(sys.argv) > 1 else "keys-v2.json")
OLD_KEY = Path.home() / ".cache/wirecat-experiment-b/r3/key.md"


class judge:  # noqa: N801  the key note as judge.py builds it (judge.py runs on import, so it is not imported)
  MADRID = ZoneInfo("Europe/Madrid")

  @staticmethod
  def key_note(qid: str, item: dict) -> str:
    lines: dict[str, str] = {}
    if qid.isdigit():
      match = re.search(rf"^### K{qid}\n(.*?)(?=^### K|\Z)", OLD_KEY.read_text(), re.M | re.S)
      if match:
        keep = re.findall(r"^- \*\*(Answer|Wrong detail|Checklist|Scoring)(:\*\*|:)(.*?)(?=^- \*\*|\Z)", match[1],
                          re.M | re.S)
        lines = {name: " ".join((body.replace("**", "", 1) if name == "Checklist" else body).split())
                 for name, _, body in keep}
    lines |= item.get("key_override", {})
    note = "\n".join(f"{name}: {body}" for name, body in lines.items())
    return "\n".join(part for part in (note, item.get("scoring_addendum", "")) if part)


def main() -> None:
  keys = json.loads(KEYS.read_text())
  OUT.mkdir(parents=True, exist_ok=True)
  for qid, item in keys.items():
    page = json.loads((ROOT / "reviews/idea6/base65-page" / f"{qid}.json").read_text())["stdout"]
    lines = [f"# Question {qid} (set {item['set']})", "", f"Question text: «{item['question']}»", "",
             "## Key note", "", judge.key_note(qid, item) or "(none)", "", "## Key messages", ""]
    for m in item["messages"]:
      date = datetime.fromtimestamp(m["sent_at_ms"] / 1000, judge.MADRID).date().isoformat()
      text = " ".join(m["text"].split())[:500]
      lines.append(f"- [{m['message_id']}] {m['chat_title']} · {date} · {m['sender']}: {text}")
    lines += ["", "## Candidates: the search page for the question text (pinned build, store copy)", "", "```",
              page.strip(), "```", ""]
    (OUT / f"{qid}.md").write_text("\n".join(lines))
  print(f"{len(keys)} files in {OUT}")


if __name__ == "__main__":
  main()
