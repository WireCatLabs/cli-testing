#!/usr/bin/env python3
"""The fenghaoran corpus into hosted Mem0: one add per record, fact extraction on (`infer`), the record's own time.

    python3 -I ingest_mem0.py

As mem0_byok_run.py of the LoCoMo page adds a session, with one change: `timestamp` is the record's time, so a
memory is dated to the day it happened, not to the upload (checked on one record: created_at 2025-01-12). Writes a
status CSV, one row per record, and skips records it marks done on a restart. The key is read from the keyring
(mem0 / wirecat) in this process.
"""

import csv
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

LOCOMO_HARNESS = Path("/var/tmp/wcat-p1/harness")
CORPUS = Path("/var/tmp/wcat-lb1/fixtures/fenghaoran/corpus.jsonl")
STATUS = Path("/var/tmp/wcat-lb1/logs/ingest-mem0.csv")
USER = "wcat-lb1-fhr"

sys.path.insert(0, str(LOCOMO_HARNESS))
from provider_retrieval import MEM0, Api, keyring_secret  # noqa: E402


def main():
    api = Api(MEM0, "Token " + keyring_secret("mem0"))
    records = [json.loads(line) for line in CORPUS.read_text().splitlines()]
    done = set()
    if STATUS.exists():
        done = {row[0] for row in csv.reader(STATUS.open()) if row[1] == "ok"}
    todo = [(index, record) for index, record in enumerate(records) if f"r{index + 1:04}" not in done]
    print(f"status: {STATUS}; {len(todo)} of {len(records)} to add", flush=True)
    started = time.time()

    def add(item):
        index, record = item
        rid = f"r{index + 1:04}"
        body = {"messages": [{"role": "user", "content": record["text"]}], "user_id": USER, "agent_id": "wirecat-bench",
                "metadata": {"rid": rid}, "infer": True,
                "timestamp": int(datetime.fromisoformat(record["timestamp"]).timestamp())}
        try:
            reply = api.request("POST", "/v3/memories/add/", body)
            return rid, "ok", reply.get("event_id", "")
        except RuntimeError as error:
            return rid, "error", str(error)[:300]

    with ThreadPoolExecutor(max_workers=4) as pool, STATUS.open("a", newline="") as sink:
        writer = csv.writer(sink)
        for count, (rid, status, detail) in enumerate(pool.map(add, todo), 1):
            writer.writerow([rid, status, detail, datetime.now().isoformat(timespec="seconds")])
            sink.flush()
            if count % 100 == 0 or status != "ok":
                print(f"{count}/{len(todo)} {rid} {status} {detail[:120]} {time.time() - started:.0f}s", flush=True)
    print(f"submitted in {time.time() - started:.0f}s", flush=True)


if __name__ == "__main__":
    main()
