#!/usr/bin/env python3
"""The fenghaoran corpus into this run's local Honcho, as the LoCoMo page's ingest_honcho.py does: one workspace,
the owner as a peer, one Honcho session per record source, one message per record dated to the record.

    python3 -I ingest_honcho.py --start 0 --stop 150     # a slice first, to measure time and tokens
    python3 -I ingest_honcho.py --start 150              # the rest

LifeBench records are not turns of a chat, so every message is the owner's (they are the owner's phone records).
After the send the owner's session membership is backdated, then the script waits until the deriver queue is empty.
A status CSV has one row per batch of 50 messages; a restart skips batches it marks done.
"""

import argparse
import csv
import json
import subprocess
import time
import urllib.request
from datetime import datetime
from pathlib import Path

BASE = "http://127.0.0.1:18010"
WORKSPACE = "wcat-lb1-fhr"
PEER = "feng-haoran"
CORPUS = Path("/var/tmp/wcat-lb1/fixtures/fenghaoran/corpus.jsonl")
STATUS = Path("/var/tmp/wcat-lb1/logs/ingest-honcho.csv")
OUT = Path("/var/tmp/wcat-lb1/logs")
SERVER = Path(__file__).resolve().parent / "engine_server.py"
BATCH = 50


def call(method, path, body=None, timeout=120):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as reply:
        return json.load(reply)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--start", type=int, default=0)
    parser.add_argument("--stop", type=int)
    args = parser.parse_args()
    records = [json.loads(line) for line in CORPUS.read_text().splitlines()]
    stop = args.stop or len(records)
    done = {row[0] for row in csv.reader(STATUS.open()) if row[1] == "ok"} if STATUS.exists() else set()
    w = f"/v3/workspaces/{WORKSPACE}"
    call("POST", "/v3/workspaces", {"id": WORKSPACE})
    call("POST", w + "/peers", {"id": PEER})
    for kind in sorted({record["kind"] for record in records}):
        call("POST", w + "/sessions", {"id": kind.replace("_", "-"), "peers": {PEER: {}}})
    print(f"status: {STATUS}", flush=True)
    started = time.time()
    chunk = list(enumerate(records))[args.start:stop]
    with STATUS.open("a", newline="") as sink:
        writer = csv.writer(sink)
        for kind in sorted({record["kind"] for _, record in chunk}):
            mine = [(index, record) for index, record in chunk if record["kind"] == kind]
            for first in range(0, len(mine), BATCH):
                part = mine[first:first + BATCH]
                key = f"{kind}-{part[0][0]:05}"
                if key in done:
                    continue
                messages = [{"peer_id": PEER, "content": record["text"], "created_at": record["timestamp"],
                             "metadata": {"rid": f"r{index + 1:04}", "kind": kind}} for index, record in part]
                try:
                    call("POST", w + f"/sessions/{kind.replace('_', '-')}/messages", {"messages": messages})
                    writer.writerow([key, "ok", len(messages), datetime.now().isoformat(timespec="seconds")])
                except OSError as error:
                    writer.writerow([key, "error", str(error)[:200], datetime.now().isoformat(timespec="seconds")])
                sink.flush()
        print(f"submitted {len(chunk)} records in {time.time() - started:.0f}s", flush=True)
    subprocess.run(["python3", "-I", str(SERVER), "honcho", "backdate", WORKSPACE], check=True, capture_output=True)
    submitted = time.time() - started
    while True:
        queue = call("GET", w + "/queue/status")
        pending = queue.get("pending_work_units", 0) + queue.get("in_progress_work_units", 0)
        if not pending:
            break
        print(f"{time.time() - started:.0f}s queue {json.dumps(queue)[:200]}", flush=True)
        time.sleep(30)
    result = {"workspace": WORKSPACE, "records": [args.start, stop], "submit_s": round(submitted, 1),
              "until_derived_s": round(time.time() - started, 1), "queue": queue}
    (OUT / f"ingest-honcho-{args.start}-{stop}.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
