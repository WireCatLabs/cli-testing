"""Turn the hand-written chat files into synthetic.jsonl, freeze the chat-grouped 5-fold split and hash everything.

Metadata comes from the chat header and the sender profile, never from a message's labels.
"""
import hashlib
import json
import random
import re
from pathlib import Path

import numpy as np
from sklearn.model_selection import StratifiedGroupKFold

ROOT = Path("/home/leemour/.cache/wcat-bench2/classifiers")
SRC = ROOT / "data/src"
OUT = ROOT / "data/synthetic.jsonl"
FOLDS = ROOT / "data/folds.json"
MANIFEST = ROOT / "data/FREEZE.json"
LINK = re.compile(r"https?://|\b[\w-]+\.(example|top|xyz|ru|com|org|test)\b|t\.me/|youtu\.be|@\w+\.\w+", re.I)
MAIL_FLAGS = ["bulk", "replied", "opened", "dkim", "spamfolder", "replyto", "spoof"]
REMEMBER_SCOPE = {"dm", "small_group", "mail", "service"}
HOURS = {
  "dm": list(range(8, 24)) + [0],
  "small_group": list(range(8, 24)),
  "mail": list(range(0, 24)),
  "service": list(range(0, 24)),
  "large_group": list(range(7, 24)) + [0, 1],
  "channel": list(range(7, 23)),
}


def parse():
  rows = []
  for path in sorted(SRC.glob("*.txt")):
    chat = senders = None
    for line in path.read_text().splitlines():
      if not line.strip():
        continue
      if line.startswith("# chat "):
        _, _, chat_id, kind, size, lang = line.split()
        chat = {"chat_id": chat_id, "chat_type": kind, "chat_size": int(size), "lang": lang}
        senders = {}
        continue
      if line.startswith("@ "):
        parts = line[2:].split()
        attrs = dict(p.split("=") for p in parts[1:])
        senders[parts[0]] = {k: int(v) for k, v in attrs.items()}
        continue
      sender, flags, labels, text = [p.strip() for p in line.split(" | ", 3)]
      prof = senders[sender]
      code, _, content = labels.partition(":")
      idx = len(rows)
      rnd = random.Random(f"{chat['chat_id']}-{idx}")
      row = {
        "id": f"m{idx:04d}",
        **chat,
        "sender": sender,
        "sender_is_me": prof.get("me", 0),
        "sender_is_bot": prof.get("bot", 0),
        "sender_hist": prof.get("hist", 0),
        "forwarded": int("f" in flags),
        "is_reply": int("r" in flags),
        "hour": rnd.choice(HOURS[chat["chat_type"]]),
        "has_link": int(bool(LINK.search(text))),
        "length": len(text),
        **{f"mail_{k}": (prof.get(k, 0) if chat["chat_type"] == "mail" else 0) for k in MAIL_FLAGS},
        "text": text.replace("\\n", "\n"),
        "spam": int("S" in code),
        "bot": int("B" in code),
        "remember": int("R" in code) if chat["chat_type"] in REMEMBER_SCOPE else None,
        "content": content or None,
      }
      rows.append(row)
  return rows


def sha(path):
  return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
  rows = parse()
  OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
  y = [f"{r['spam']}{r['bot']}{r['remember'] or 0}" for r in rows]
  groups = [r["chat_id"] for r in rows]
  folds = np.zeros(len(rows), int)
  for k, (_, test) in enumerate(StratifiedGroupKFold(5, shuffle=True, random_state=0).split(rows, y, groups)):
    folds[test] = k
  FOLDS.write_text(json.dumps({r["id"]: int(f) for r, f in zip(rows, folds)}))
  manifest = {
    "frozen_at": "2026-12-01",
    "files": {str(p.relative_to(ROOT)): sha(p) for p in [OUT, FOLDS, ROOT / "data/LABEL-GUIDE.md"]},
    "split": "StratifiedGroupKFold(5, shuffle, seed 0), groups = chat_id, strata = spam/bot/remember combination",
    "remember_scope": sorted(REMEMBER_SCOPE),
    "content_scope": ["large_group", "channel"],
    "thresholds": {
      "trained_models": "probability >= 0.5 (logistic regression with balanced class weights; fastText prob)",
      "zero_shot": "cosine margin threshold picked on the training folds for max F1 (no model training)",
      "mail_rule_spam": "reimplemented score >= 3",
    },
    "metrics": "macro-F1 (binary: mean of both classes; content: mean of 5 classes), PR-AUC (average precision; "
    "content: macro one-vs-rest), 95% CI by bootstrap over chats (1000 resamples)",
    "useful_dropped": "spam threshold = lowest out-of-fold threshold with spam precision >= 0.95; report the share "
    "of remember=1 messages at or above it",
    "decision_rule": "pick the cheapest network-silent contestant within 3 macro-F1 points of the best per task; "
    "gaps under 5 points are noise at this size",
  }
  MANIFEST.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
  n = len(rows)
  print("messages", n, "chats", len(set(groups)))
  for k in ["chat_type", "lang", "content"]:
    print(k, {v: sum(r[k] == v for r in rows) for v in sorted({str(r[k]) for r in rows}) if v != "None"}
          if k != "content" else {v: sum(r[k] == v for r in rows) for v in ["event", "fact", "qa", "ad", "chatter"]})
  print("spam", sum(r["spam"] for r in rows), "bot", sum(r["bot"] for r in rows),
        "remember", sum(r["remember"] or 0 for r in rows), "of", sum(r["remember"] is not None for r in rows))
  print("len<20", sum(r["length"] < 20 for r in rows), "len>=500", sum(r["length"] >= 500 for r in rows))
  print("fold sizes", np.bincount(folds).tolist())


main()
