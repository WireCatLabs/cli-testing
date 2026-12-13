"""Waits up to 165 s for any of the given texts to appear in LOG after the line holding MARK; prints the matching
lines after MARK. Exit 0 found, 2 not yet.

  /usr/bin/python3 -I wait_log.py <mark> <text> [<text> ...]
"""
import os
import sys
import time

LOG = f"{os.environ['WCAT_REAL_R1_DIR']}/chain-stage2.log"
mark, wanted = sys.argv[1], sys.argv[2:]
show = ('"row"', '"passed"', " exit ", " $ ", "Traceback", "chain done")
end = time.time() + 165
while True:
  text = open(LOG).read()
  tail = text[text.rfind(mark):] if mark in text else ""
  if any(w in tail for w in wanted) or time.time() > end:
    for line in tail.splitlines():
      if any(s in line for s in show):
        print(line[:300])
    sys.exit(0 if any(w in tail for w in wanted) else 2)
  time.sleep(10)
