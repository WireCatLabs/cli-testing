"""Question audit: a compact view of audit/input/<qid>.md for my own pass (key note and messages cut, the first 12
page hits as chat · date · sender · excerpt). No verdicts or judge results.

  python3 -I audit_compact.py <qid,qid,...>
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HIT = re.compile(r"^msg:telegram/\d+/(-?\d+)/(\d+) · (\S+) \S+ \S+ · (.*)$")


def compact(qid: str) -> str:
  text = (ROOT / "audit/input" / f"{qid}.md").read_text()
  head, _, page = text.partition("## Candidates")
  head = re.sub(r"\n\n+", "\n", head)
  out = []
  key_lines = 0
  for line in head.splitlines():
    if line.startswith(("Also acceptable", "## ", "# Question")) and not line.startswith("# Question"):
      continue
    if line.startswith("- ["):
      key_lines += 1
      if key_lines > 4:
        continue
      line = line[:150]
    out.append(line[:200] + ("…" if len(line) > 200 else ""))
  if key_lines > 4:
    out.append(f"  (+{key_lines - 4} more key messages)")
  hits = [m for line in page.splitlines() if (m := HIT.match(line))][:10]
  out.append("Candidates:")
  for n, m in enumerate(hits, 1):
    out.append(f"  {n}. [{m[2]}] {m[3]} · {m[4][:130]}")
  return "\n".join(out)


if __name__ == "__main__":
  for qid in sys.argv[1].split(","):
    print(compact(qid), "\n")
