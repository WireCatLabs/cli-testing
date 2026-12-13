import glob
import json
import os
import re
import sys

BASE = os.environ["WCAT_TRANSCRIPTS_DIR"]
SECRET_RE = re.compile(r"(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|xox[bp]-|AKIA[0-9A-Z]{12,}|eyJ[A-Za-z0-9_-]{20,}\.|"
                       r"[0-9]{8,10}:[A-Za-z0-9_-]{30,}|(api[_-]?key|token|password|secret)\s*[:=]\s*\S{12,})", re.I)

prefix, start, end = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
width = int(sys.argv[4]) if len(sys.argv) > 4 else 600
mode = sys.argv[5] if len(sys.argv) > 5 else "all"
path = [p for p in glob.glob(f"{BASE}/*/{prefix}*.jsonl")][0]


def clean(s):
  s = s if isinstance(s, str) else json.dumps(s, ensure_ascii=False)
  if SECRET_RE.search(s):
    s = SECRET_RE.sub("[REDACTED]", s)
  return s.replace("\n", " ⏎ ")[:width]


with open(path, errors="replace") as f:
  for n, line in enumerate(f, 1):
    if n < start:
      continue
    if n > end:
      break
    try:
      r = json.loads(line)
    except Exception:
      continue
    t = r.get("type")
    c = (r.get("message") or {}).get("content")
    if t == "user":
      if isinstance(c, str):
        print(n, "U:", clean(c))
      elif isinstance(c, list):
        for x in c:
          if x.get("type") == "text":
            print(n, "U:", clean(x["text"]))
          elif x.get("type") == "tool_result" and mode == "all":
            cc = x.get("content")
            if isinstance(cc, list):
              cc = " ".join(y.get("text", "") for y in cc if isinstance(y, dict))
            print(n, "   R:", clean(cc))
    elif t == "assistant" and isinstance(c, list):
      for x in c:
        if x.get("type") == "text":
          print(n, "A:", clean(x["text"]))
        elif x.get("type") == "tool_use" and mode == "all":
          print(n, "   T:", clean(x.get("input", {}).get("command") or x.get("input")))
