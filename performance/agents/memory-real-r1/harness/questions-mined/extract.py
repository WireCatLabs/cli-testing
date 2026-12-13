import glob
import json
import os
import re

BASE = os.environ["WCAT_TRANSCRIPTS_DIR"]
OUT = os.path.join(os.environ["WCAT_REAL_R1_DIR"], "questions-mined/extract.jsonl")
PROJECTS = os.environ["WCAT_MINE_PROJECTS"].split(",")
TOOL_RE = re.compile(r"(^|[\s;|&(/])(tg|wcat|memo|max|mail|gmail|notion|qmd)\s+\S")
SECRET_RE = re.compile(r"(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|xox[bp]-|AKIA[0-9A-Z]{12,}|eyJ[A-Za-z0-9_-]{20,}\.|"
                       r"[0-9]{8,10}:[A-Za-z0-9_-]{30,}|(api[_-]?key|token|password|secret)\s*[:=]\s*\S{12,})", re.I)

fd = os.open(OUT, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
out = os.fdopen(fd, "w")
for proj in PROJECTS:
  for path in sorted(glob.glob(f"{BASE}/{proj}/*.jsonl")):
    with open(path, errors="replace") as f:
      for n, line in enumerate(f, 1):
        if '"type":"user"' not in line[:400] and '"type":"assistant"' not in line[:400] and '"type": "user"' not in line[:400]:
          if '"tool_use"' not in line:
            continue
        try:
          rec = json.loads(line)
        except Exception:
          continue
        t = rec.get("type")
        msg = rec.get("message") or {}
        content = msg.get("content")
        ts = rec.get("timestamp", "")
        if t == "user" and not rec.get("isMeta") and not rec.get("toolUseResult"):
          texts = []
          if isinstance(content, str):
            texts = [content]
          elif isinstance(content, list):
            texts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]
          text = "\n".join(texts).strip()
          if not text or text.startswith("<command-") or text.startswith("<local-command") or text.startswith("<task-notification"):
            continue
          if SECRET_RE.search(text):
            text = "[SKIPPED: looks like a secret]"
          out.write(json.dumps({"p": proj[23:], "f": os.path.basename(path)[:8], "n": n, "ts": ts, "k": "U",
                                "t": text[:3000]}, ensure_ascii=False) + "\n")
        elif t == "assistant" and isinstance(content, list):
          for c in content:
            if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") == "Bash":
              cmd = (c.get("input") or {}).get("command", "")
              if TOOL_RE.search(cmd) and not SECRET_RE.search(cmd):
                out.write(json.dumps({"p": proj[23:], "f": os.path.basename(path)[:8], "n": n, "ts": ts, "k": "C",
                                      "t": cmd[:600]}, ensure_ascii=False) + "\n")
out.close()
