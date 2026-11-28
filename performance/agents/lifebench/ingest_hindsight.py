#!/usr/bin/env python3
"""The fenghaoran corpus into this run's local Hindsight, one bank, as the LoCoMo page's ingest_hindsight.py does
(same endpoints, one retain item per record with its own time), then the LLM tokens Hindsight reports.

    python3 -I ingest_hindsight.py --start 0 --stop 150     # a slice first, to measure time and tokens
    python3 -I ingest_hindsight.py --start 150              # the rest

Records go in batches of 10 items per async request. A status CSV has one row per batch; a restart skips batches
it marks done.
"""

import argparse
import csv
import json
import time
import urllib.request
from datetime import datetime
from pathlib import Path

BASE = "http://127.0.0.1:18898"
BANK = "wcat-lb1-fhr"
CORPUS = Path("/var/tmp/wcat-lb1/fixtures/fenghaoran/corpus.jsonl")
STATUS = Path("/var/tmp/wcat-lb1/logs/ingest-hindsight.csv")
OUT = Path("/var/tmp/wcat-lb1/logs")
BATCH = 10


def call(method, path, body=None, timeout=300):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as reply:
        return json.load(reply)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--stop", type=int)
    parser.add_argument("--no-consolidation", action="store_true", help="wait for retains only")
    args = parser.parse_args()
    prefix = f"/v1/default/banks/{BANK}"
    records = [json.loads(line) for line in CORPUS.read_text().splitlines()]
    stop = args.stop or len(records)
    done = {row[0] for row in csv.reader(STATUS.open()) if row[1] == "ok"} if STATUS.exists() else set()
    call("PUT", prefix, {})
    print(f"status: {STATUS}", flush=True)
    started = time.time()
    with STATUS.open("a", newline="") as sink:
        writer = csv.writer(sink)
        for first in range(args.start, stop, BATCH):
            key = f"b{first:05}"
            if key in done:
                continue
            items = [{"content": record["text"], "timestamp": record["timestamp"],
                      "context": f"phone record ({record['kind']})", "document_id": f"r{index + 1:04}",
                      "metadata": {"rid": f"r{index + 1:04}"}}
                     for index, record in enumerate(records[first:min(first + BATCH, stop)], first)]
            try:
                call("POST", prefix + "/memories", {"items": items, "async": True})
                writer.writerow([key, "ok", len(items), datetime.now().isoformat(timespec="seconds")])
            except OSError as error:
                writer.writerow([key, "error", str(error)[:200], datetime.now().isoformat(timespec="seconds")])
            sink.flush()
            if (first - args.start) % 200 == 0:
                print(f"submitted up to r{first + BATCH:04} {time.time() - started:.0f}s", flush=True)
    submitted = time.time() - started
    while True:
        stats = call("GET", prefix + "/stats")
        # With auto-consolidation off (engine_server.py) pending_consolidation only grows: wait for retains alone.
        if not stats.get("pending_operations") and (args.no_consolidation or not stats.get("pending_consolidation")):
            break
        print(f"{time.time() - started:.0f}s pending ops={stats.get('pending_operations')} "
              f"consolidation={stats.get('pending_consolidation')}", flush=True)
        time.sleep(30)
    llm = call("GET", prefix + "/llm-requests/stats?period=30d")
    result = {"bank": BANK, "version": call("GET", "/version"), "records": [args.start, stop],
              "submit_s": round(submitted, 1), "until_consolidated_s": round(time.time() - started, 1),
              "stats": stats, "llm": llm}
    (OUT / f"ingest-hindsight-{args.start}-{stop}.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({k: result[k] for k in ("records", "submit_s", "until_consolidated_s")}), flush=True)
    print(json.dumps(llm)[:800])


if __name__ == "__main__":
    main()
