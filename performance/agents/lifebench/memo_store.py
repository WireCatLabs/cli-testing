#!/usr/bin/env python3
"""Only the store of memo_clean.py: sources with real senders and titles, notes and mail loaded, then embedded.

    python3 -I -B memo_store.py --baseline <kg>/memo_baseline.py --fixture <fixture> --output <new dir> \
        --memo <memo> --mail <mail> --model embeddinggemma

memo_baseline.py (perf/kg-memory-10k-prep at 2a59831) also runs five search passes over every question to score
recall. On memo 0.154.0 its `--exact` pass stops at the first question that reads as a field query ("check: on"
is the field `check`). The agent runs need the store, not those numbers, so this runs its loading steps alone.
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import memo_clean


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--fixture", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--memo", required=True)
    parser.add_argument("--mail", required=True)
    parser.add_argument("--model", default="embeddinggemma")
    args = parser.parse_args()
    baseline = memo_clean.load_baseline(args.baseline)
    memo_clean.install(baseline)
    args.output.mkdir(parents=True, exist_ok=False)
    root = args.output.resolve()
    records = [json.loads(line) for line in (args.fixture / "corpus.jsonl").read_text().splitlines()]
    memo = baseline.Memo(args.memo, root / "memo")
    names = baseline.write_sources(records, root / "data")
    (root / "names.json").write_text(json.dumps(names, ensure_ascii=False) + "\n")
    timings = {}
    folder, timings["folders_add_s"] = memo.json("folders", "add", str(root / "data/notes"), "--format", "markdown")
    notes, timings["sync_notes_no_embed_s"] = memo.json("sync", "--only", "notes", "--no-embed")
    mail, timings["sync_mail_no_embed_s"] = baseline.load_mail(memo, root / "data", args.mail)
    terms = ["--accept-terms"] if args.model.startswith("embeddinggemma") else []
    timings["model_download_s"] = memo.json("models", "download", args.model, *terms)[1]
    memo.json("models", "set", args.model)
    embedded, timings["sync_embed_s"] = baseline.embed(memo, folder["item"]["id"])
    info = memo.json("store", "info")[0]["item"]
    result = {"memo_version": memo.run("--version")[0].strip(), "records": len(records),
              "notes": notes["item"].get("notes"), "mail": mail, "embedding": embedded, "timings": timings,
              "store_bytes": baseline.store_bytes(info)}
    (root / "store.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
