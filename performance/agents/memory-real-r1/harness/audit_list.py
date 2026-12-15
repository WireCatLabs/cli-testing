"""Question audit: the private list for the owner (audit/audit-list.md), written after both opinions.

  python3 -I audit_list.py

Per question: set, question text, the key (messages cut to 160 characters), both opinions with their reasons (the
reasons name the competing candidates), the keys-v3 outcome, and, joined only now, the past results: sessions and
both-judges-correct across the tournament, batches, rounds x and y and the full round 2. Flagged, disagreed and
owner-ruled questions come first.
"""
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import sv_run  # noqa: E402
import sv_table  # noqa: E402

MADRID = ZoneInfo("Europe/Madrid")


def past() -> dict:
  out: dict = {}
  for round_ in ("1", "2", "b1", "b2", "x", "y"):
    for arm in sv_run.arms(round_):
      for run in sv_table.runs_of(round_, arm):
        for q, v in sv_table.verdicts(run).items():
          cell = out.setdefault(q, [0, 0])
          cell[0] += 1
          cell[1] += v.get("claude") == "R" and v.get("gpt") == "R"
  for q, v in sv_table.verdicts("full-r2b").items():  # the full round 2, wcat on every keyed question
    cell = out.setdefault(q, [0, 0])
    cell[0] += 1
    cell[1] += v.get("claude") == "R" and v.get("gpt") == "R"
  return out


def main() -> None:
  v3 = json.loads((ROOT / "keys-v3.json").read_text())
  audit = json.loads((ROOT / "audit" / "audit.json").read_text())
  results = past()
  ruled = {"H4": "owner: underspecified (NEED-85)", "H8": "owner: answer correct, key widened (NEED-85)",
           "4": "owner: answer correct, key widened (NEED-85)"}

  def order(q: str) -> tuple:
    a = audit[q]
    return (0 if q in ruled else 1 if a["state"] == "disagree" else 2 if a["mine"] == "flag" else 3, a["set"], q)

  lines = ["# Question audit: the list for the owner (2026-12-15)", "",
           "Private. Rule, method and counts: PILOT \"Question audit\". Order: owner's rulings, disagreements, agreed "
           "flags, then the rest. Past results were joined after both opinions were written.", "",
           "| set | questions | I flagged | second opinion read | second flagged | moved to underspecified | "
           "disagreements |", "|---|---:|---:|---:|---:|---:|---:|"]
  for name in ("old30", "held20", "fresh15"):
    qs = [a for a in audit.values() if a["set"] == name]
    lines.append(f"| {name} | {len(qs)} | {sum(a['mine'] == 'flag' for a in qs)} | "
                 f"{sum(a['second'] is not None for a in qs)} | {sum(a['second'] == 'flag' for a in qs)} | "
                 f"{sum(v3[q]['set'] == 'underspecified' for q, a in audit.items() if a['set'] == name)} | "
                 f"{sum(a['state'] == 'disagree' for a in qs)} |")
  lines.append("")
  for q in sorted(audit, key=order):
    a, item = audit[q], v3[q]
    sessions, correct = results.get(q, [0, 0])
    outcome = ("moved to underspecified" if item["set"] == "underspecified" else
               "key widened" if q in ("H8", "4") else
               "stays; the opinions disagree, for the owner" if a["state"] == "disagree" else "stays")
    lines += [f"## {q} ({a['set']}): {outcome}", "", f"- **Question:** «{item['question']}»", "- **Key:**"]
    for m in item["messages"][:4]:
      date = datetime.fromtimestamp(m["sent_at_ms"] / 1000, MADRID).date().isoformat()
      lines.append(f"  - [{m['message_id']}] {m['chat_title']} · {date} · {m['sender']}: "
                   f"{' '.join(m['text'].split())[:160]}")
    if len(item["messages"]) > 4:
      lines.append(f"  - (+{len(item['messages']) - 4} more)")
    lines.append(f"- **My verdict:** {a['mine']}: {a['mine_reason']}")
    lines.append(f"- **Second opinion:** {a['second']}: {a['second_reason']}" if a["second"] else
                 "- **Second opinion:** not sampled")
    if q in ruled:
      lines.append(f"- **Ruling:** {ruled[q]}")
    lines += [f"- **Past results (joined after the decision):** both judges correct in {correct} of {sessions} "
              "judged sessions", ""]
  (ROOT / "audit" / "audit-list.md").write_text("\n".join(lines))
  print(f"{len(audit)} questions → audit/audit-list.md")


if __name__ == "__main__":
  main()
