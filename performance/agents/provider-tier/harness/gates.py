"""Gate scan over the provider-tier stage results: validity, leaks, web, other tools, owner strings, hosts."""

import gzip
import json
import os
import sys
from collections import Counter
from pathlib import Path

RUNS = Path(os.environ["WCATBENCH_R3_RUNS"]) / "1x"
OWNER = tuple(os.environ["PT_OWNER_MARKERS"].split(","))
HOSTS = {"api.anthropic.com", "chatgpt.com", "auth.openai.com", "api.kimi.ai"}
sets = sys.argv[1:] or ["heldout-1", "heldout-2", "heldout-3", "unans-1"]
stats: Counter = Counter()
for name in sets:
    for results in sorted((RUNS / name).glob("*-r[12]/results.jsonl")):
        stage = results.parent.name
        for line in results.read_text().splitlines():
            r = json.loads(line)
            stats["sessions"] += 1
            problems = []
            if not r.get("valid"):
                problems.append(f"invalid {r.get('outcome')}")
            if r.get("leaks"):
                problems.append(f"leaks {r['leaks']}")
            if r.get("web"):
                problems.append(f"web {r['web']}")
            others = [c["command"][:60] for c in r.get("per_call") or [] if c.get("tool") not in ("terminal", "skill_view")
                      or str(c.get("command") or "").startswith("[")]
            if others:
                problems.append(f"other tools {others}")
            trial = results.parent / "sessions" / "trials" / r["row"] / r["question"]
            texts = []
            for f in ("events.jsonl", "stdout.txt", "stderr.txt", "system-prompt.txt"):
                if (trial / f).exists():
                    texts.append((trial / f).read_text(errors="replace"))
            if (trial / "transcript.db.gz").exists():
                texts.append(gzip.open(trial / "transcript.db.gz").read().decode(errors="replace"))
            texts.append(r.get("answer") or "")
            hits = [o for o in OWNER if any(o in t for t in texts)]
            if hits:
                problems.append(f"owner strings {hits}")
            egress = trial / "out" / "egress.jsonl"
            if egress.exists():
                for e in egress.read_text().splitlines():
                    e = json.loads(e)
                    host = e.get("host") or ""
                    if e.get("allowed") and host not in HOSTS:
                        problems.append(f"host {host}")
            refused = sum(1 for c in r.get("per_call") or [] if "approval" in str(c.get("command"))[:0])
            stats["memory"] += int((r.get("r3") or {}).get("memory") or 0)
            if problems:
                stats["problem_sessions"] += 1
                print(name, stage, r["question"], "; ".join(problems))
print(dict(stats))
