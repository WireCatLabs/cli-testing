"""The terminal commands of one session, in order, from its Hermes transcript (no outputs). Private: read locally.

  python3 -I commands.py <trial folder>
"""
import gzip
import json
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path

trial = Path(sys.argv[1])
with tempfile.NamedTemporaryFile(suffix=".db") as copy:
  with gzip.open(trial / "transcript.db.gz") as source:
    shutil.copyfileobj(source, copy)
  copy.flush()
  db = sqlite3.connect(copy.name)
  for (calls,) in db.execute("select tool_calls from messages where role = 'assistant' and tool_calls is not null"):
    for call in json.loads(calls):
      args = json.loads(call["function"]["arguments"])
      print(call["function"]["name"], "|", str(args.get("command", args))[:220].replace("\n", " ⏎ "))
