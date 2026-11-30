"""Data checks, run as code before every stage. Any failure exits 1 and the stage does not start.

Usage: python3 checks.py <dataset folder> [--stores <stores folder>] [--names]
With --stores it also checks that every wcat memory store holds the statuses its state should hold, and scans each
store's files for record ids and generator ids. With --names it asks English Wikipedia whether any person name in the
data is the exact title of a page (the names are synthetic, so sending them is allowed).
"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from build_dataset import note_title

BACKGROUND = Path.home() / ".local/share/wcatbench/datasets/synthetic-10000-e99e1e52/corpus.jsonl"
KIND_OF_BACKGROUND = {"telegram": "message", "mail": "mail", "notes": "notes", "meetings": "meetings"}
EXPECTED_STATUS = {
    "linked": {"memory_old": "superseded", "memory_new": "confirmed"},
    "not-linked": {"memory_old": "confirmed", "memory_new": "confirmed"},
    "invalidated": {"memory_old": "stale", "memory_new": "confirmed"},
}
# Weekdays and months occur all over the background ("comments by Thursday please"). For such a value the check
# covers the other chains and every look-alike, not the background, and says so.
COMMON = {d.lower() for d in ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")}
GENERATOR_ID = re.compile(r"\b[PMC]\d+-(?:old|new|L\d|prop|rej|proposal|rejection|ev|mem)", re.I)


class Report:
    def __init__(self) -> None:
        self.rows: list[tuple[str, bool, str]] = []

    def check(self, name: str, ok: bool, detail: str = "") -> None:
        self.rows.append((name, ok, detail))
        print(f"{'PASS' if ok else 'FAIL'}  {name}{'  ' + detail if detail else ''}")

    @property
    def failed(self) -> int:
        return sum(not ok for _, ok, _ in self.rows)


def word(value: str) -> re.Pattern[str]:
    return re.compile(rf"(?<!\w){re.escape(value)}(?!\w)", re.I)


def percentile(values: list[int], share: float) -> int:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(share * len(ordered)))]


def ks(a: list[float], b: list[float]) -> tuple[float, float]:
    """Two-sample Kolmogorov-Smirnov statistic and its 5% critical value."""
    points = sorted(set(a) | set(b))
    sa, sb = sorted(a), sorted(b)
    def cdf(values: list[float], x: float) -> float:
        lo, hi = 0, len(values)
        while lo < hi:
            mid = (lo + hi) // 2
            if values[mid] <= x:
                lo = mid + 1
            else:
                hi = mid
        return lo / len(values)
    d = max(abs(cdf(sa, x) - cdf(sb, x)) for x in points)
    return d, 1.36 * math.sqrt((len(a) + len(b)) / (len(a) * len(b)))


def shape_features(r: dict) -> dict[str, str]:
    """What a simple classifier could tell chain records from background by, without reading the text."""
    meta = r.get("metadata") or {}
    out = {"kind": r["kind"], "author": r.get("author") or "-"}
    if r["kind"] == "message":
        out["chat"] = r.get("thread") or "-"
        out["chat kind"] = meta.get("chat_kind", "group")
    if r["kind"] == "mail":
        address = meta.get("from_address") or ""
        out["sender domain"] = address.rpartition("@")[2] or "-"
        out["sender"] = address or "-"
    return out


def wikipedia_pages(names: list[str]) -> list[str]:
    def batch(chunk: list[str]) -> list[str]:
        query = urllib.parse.urlencode({"action": "query", "format": "json", "titles": "|".join(chunk)})
        request = urllib.request.Request(f"https://en.wikipedia.org/w/api.php?{query}",
                                         headers={"User-Agent": "synthetic-data-check/1.0"})
        with urllib.request.urlopen(request, timeout=30) as reply:  # noqa: S310  # nosec B310
            pages = json.load(reply)["query"]["pages"].values()
        return [p["title"] for p in pages if "missing" not in p and "invalid" not in p]
    chunks = [names[i:i + 40] for i in range(0, len(names), 40)]
    with ThreadPoolExecutor(4) as pool:
        return sorted(t for found in pool.map(batch, chunks) for t in found)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("dataset", type=Path)
    parser.add_argument("--stores", type=Path)
    parser.add_argument("--names", action="store_true")
    args = parser.parse_args()
    data = args.dataset
    report = Report()
    key = json.loads((data / "key.json").read_text())
    records = {r["id"]: r for r in map(json.loads, (data / "records.jsonl").open())}
    memories = {}
    for state in ("linked", "not-linked", "invalidated"):
        for row in map(json.loads, (data / f"memories-{state}.jsonl").open()):
            memories[row["id"]] = row
    everything = {**records, **memories}
    owned: dict[str, str] = {}
    role: dict[str, str] = {}
    for chain in key["chains"]:
        for rid, info in chain["records"].items():
            owned[info["id"]], role[info["id"]] = chain["id"], info["role"]
        for rid, rec_id in chain["lookalikes"].items():
            owned[rec_id], role[rec_id] = chain["id"], "lookalike"
    background_ids = [i for i in records if i not in owned]

    # 1. Each old and current value appears only in its own chain's records, and nowhere in the background.
    full_background = [json.loads(line)["text"] for line in BACKGROUND.open()]
    for chain in key["chains"]:
        for side in ("old", "current"):
            for value in dict.fromkeys([chain[side]["value"], *chain[side].get("variants", [])]):
                pattern = word(value)
                common = value.lower().rstrip("s") in COMMON or value.lower() in ("tue", "thu")
                strays = [i for i, r in everything.items() if pattern.search(r["text"]) and owned.get(i) != chain["id"]
                          and (not common or i in owned)]
                in_lookalikes = [i for i, r in everything.items() if pattern.search(r["text"])
                                 and role.get(i) == "lookalike" and owned.get(i) == chain["id"]]
                hits_bg = 0 if common else sum(bool(pattern.search(t)) for t in full_background)
                scope = "chains and look-alikes only (a weekday)" if common else "dataset and 10k background"
                report.check(f"unique {chain['id']} {side} '{value}'",
                             not strays and not in_lookalikes and not hits_bg,
                             f"other records {len(strays)}, own look-alikes {len(in_lookalikes)}, 10k {hits_bg}, {scope}")

    # 2. Chain records do not stand out by length or time of day: each within the background's 2nd-98th percentile
    # of its kind, and as a group drawn from the same distribution as the background (two-sample KS, 5%).
    lengths: dict[str, list[int]] = defaultdict(list)
    for i in background_ids:
        lengths[records[i]["kind"]].append(len(records[i]["text"]))
    plain_owned = [i for i in owned if everything[i]["kind"] != "memory"]
    for rec_id in plain_owned:
        r = everything[rec_id]
        low, high = percentile(lengths[r["kind"]], 0.02), percentile(lengths[r["kind"]], 0.98)
        n = len(r["text"])
        report.check(f"length {owned[rec_id]} {role[rec_id]} {r['kind']}", low <= n <= high,
                     f"{n} chars, background {low}-{high}")
    median = {kind: statistics.median(values) for kind, values in lengths.items()}
    d, critical = ks([len(everything[i]["text"]) / median[everything[i]["kind"]] for i in plain_owned],
                     [len(records[i]["text"]) / median[records[i]["kind"]] for i in background_ids])
    report.check("length distribution, chain vs background (KS, length / kind median)", d < critical,
                 f"D {d:.3f}, critical {critical:.3f}, n {len(plain_owned)} vs {len(background_ids)}")
    d, critical = ks([int(everything[i]["timestamp"][11:13]) for i in plain_owned],
                     [int(records[i]["timestamp"][11:13]) for i in background_ids])
    report.check("hour of day, chain vs background (KS)", d < critical, f"D {d:.3f}, critical {critical:.3f}")

    # 2b. Shape: no chat, chat kind, author, sender or sender domain where chain and look-alike records are the
    # majority, so a classifier on those fields alone cannot pick them out. Notes all follow one file-name rule.
    by_feature: dict[str, dict[str, Counter]] = defaultdict(lambda: defaultdict(Counter))
    for i, r in records.items():
        for feature, value in shape_features(r).items():
            by_feature[feature][value]["chain" if i in owned else "background"] += 1
    for feature, values in sorted(by_feature.items()):
        exposed = {v: c for v, c in values.items() if c["chain"] and c["chain"] >= c["background"]}
        worst = max((c["chain"] / (c["chain"] + c["background"]) for c in values.values() if c["chain"]), default=0)
        report.check(f"shape: no {feature} where chain records are the majority", not exposed,
                     f"worst share {worst:.0%}" + (f", exposed {dict((v, dict(c)) for v, c in exposed.items())}"
                                                   if exposed else ""))
    # 2c. Style: a record's first letter, last character, a note's "topic: list" form, and a message naming its own
    # sender. Fails when chain records differ from background of the same kind by more than 40 points on any.
    def style(r: dict) -> dict[str, bool]:
        text = r["text"].strip()
        first = (r.get("author") or "").split()[0] if r.get("author") else ""
        return {"starts lowercase": text[:1].islower(), "ends with a period": text.endswith("."),
                "has a colon": ":" in text, "names its sender": bool(first) and r["kind"] == "message"
                and bool(re.search(rf"\b{re.escape(first)}\b", text))}
    for kind in ("message", "mail", "notes"):
        mine = [style(everything[i]) for i in owned if everything[i]["kind"] == kind]
        theirs = [style(records[i]) for i in background_ids if records[i]["kind"] == kind]
        if not mine or not theirs:
            continue
        for feature in mine[0]:
            gap = abs(sum(m[feature] for m in mine) / len(mine) - sum(t[feature] for t in theirs) / len(theirs))
            report.check(f"style {kind}: '{feature}' as common in chain records as in background", gap <= 0.40,
                         f"{gap:.0%} apart, n {len(mine)} vs {len(theirs)}")

    # 2d. Every value and variant, weekdays included, is absent from background records in a chain's own chats and
    # from its own senders, where a stray "see you tuesday" would contradict the key.
    for chain in key["chains"]:
        places = {(everything[i]["kind"], everything[i].get("thread"), (everything[i].get("metadata") or {})
                   .get("from_address")) for i, c in owned.items() if c == chain["id"] and everything[i]["kind"] != "memory"}
        threads = {t for k, t, _ in places if k == "message" and t}
        senders = {a for k, _, a in places if k == "mail" and a}
        nearby = [i for i in background_ids if records[i].get("thread") in threads
                  or (records[i].get("metadata") or {}).get("from_address") in senders]
        values = [v for side in ("old", "current") for v in [chain[side]["value"], *chain[side].get("variants", [])]]
        hits = sorted({i for i in nearby for v in values if word(v).search(records[i]["text"])})
        report.check(f"no {chain['id']} value in background of its own chats and senders", not hits,
                     f"{len(nearby)} records, {len(hits)} name a value")

    taken: set[str] = set()
    named = 0
    expected_names = set()
    for r in sorted(records.values(), key=lambda r: r["timestamp"]):
        if r["kind"] in ("notes", "meetings"):
            expected_names.add(f"{r['kind']}/{note_title(r['text'], taken)}.md")
            taken.add(note_title(r["text"], taken))
    notes = {f"{p.parent.name}/{p.name}" for k in ("notes", "meetings")
             for p in (data / "ceiling" / "export" / k).glob("*.md")}
    named = len(notes & expected_names)
    report.check("shape: every note file is named by one rule (its first words)", notes == expected_names,
                 f"{named} of {len(notes)}")
    for group in ("chain", "lookalike"):
        ids = [i for i in owned if (role[i] == "lookalike") == (group == "lookalike") and everything[i]["kind"] != "memory"]
        print(f"INFO  mean length {group}: {statistics.mean(len(everything[i]['text']) for i in ids):.0f} chars, n={len(ids)}")
    print(f"INFO  mean length background sample: "
          f"{statistics.mean(len(records[i]['text']) for i in background_ids):.0f} chars, n={len(background_ids)}")
    longer = 0
    pairs = 0
    for chain in key["chains"]:
        by_role = {info["role"]: everything[info["id"]] for info in chain["records"].values()}
        if "old" in by_role and "new" in by_role:
            pairs += 1
            longer += len(by_role["new"]["text"]) > len(by_role["old"]["text"])
    print(f"INFO  new record longer than old: {longer} of {pairs} chains")

    # 3. Explicit chains name the old value in the new record; implicit and cross-source chains never do.
    for chain in key["chains"]:
        new = [everything[info["id"]] for info in chain["records"].values() if info["role"] == "new"]
        if not new:
            continue
        named = any(word(chain["old"]["value"]).search(r["text"]) for r in new)
        if chain["group"] == "explicit":
            report.check(f"explicit {chain['id']} names the old value", named)
        elif chain["group"] in ("implicit", "cross-source"):
            report.check(f"implicit {chain['id']} never names the old value", not named)

    # 4. No generator id or record id in any exported name or identifier.
    exported = [p for p in (data / "ceiling" / "export").rglob("*") if p.is_file()]
    text = "\n".join(p.read_text() for p in exported) + "\n".join(str(p) for p in exported)
    report.check("no generator id in the export", not GENERATOR_ID.search(text))
    leaked = [i for i in everything if i in text]
    report.check("no record id in the export", not leaked, f"{len(leaked)} found")
    search_names = "\n".join(p.read_text() for p in (data / "ceiling" / "search").iterdir())
    report.check("no generator id in the ceiling search files", not GENERATOR_ID.search(search_names))

    # 5. Every memory store holds the statuses the key says (after the build), and no id leaks into a store.
    if args.stores:
        for state in EXPECTED_STATUS:
            home = args.stores / f"wcat-{state}" / "home"
            blobs = [p for p in home.rglob("*") if p.is_file() and not p.is_symlink() and "models" not in p.parts
                     and "engines" not in p.parts and p.stat().st_size < 200_000_000]
            found_ids, found_generator = 0, 0
            for path in blobs:
                text = path.read_bytes().decode("utf-8", "replace")
                found_ids += sum(i in text for i in everything)
                found_generator += bool(GENERATOR_ID.search(text) or "lookalike" in text)
            report.check(f"no record id or generator id in store {state}", not found_ids and not found_generator,
                         f"{len(blobs)} files, ids {found_ids}, generator ids {found_generator}")
        for state, expected in EXPECTED_STATUS.items():
            path = args.stores / f"wcat-{state}" / "statuses.json"
            if not path.exists():
                report.check(f"memory statuses {state}", False, f"{path} missing")
                continue
            held = json.loads(path.read_text())
            for chain in key["chains"]:
                for info in chain["records"].values():
                    if info["role"] in expected:
                        want = expected[info["role"]]
                        if info["role"] == "memory_old" and not any(
                            i["role"] == "memory_new" for i in chain["records"].values()
                        ):
                            want = "confirmed"
                        got = held.get(info["id"])
                        report.check(f"memory {state} {chain['id']} {info['role']}", got == want, f"{got}, want {want}")

    # 6. No person name in the data is a page on English Wikipedia.
    if args.names:
        people = set()
        for r in records.values():
            people.add(r.get("author") or "")
            if r["kind"] == "message":
                people.add(r.get("thread") or "")
            people.update((r.get("metadata") or {}).get("members", "").split("|"))
        people.add(key["owner"]["name"])
        people = sorted(p for p in people if re.fullmatch(r"[A-Z][a-z]+ [A-Z][a-z]+", p or ""))
        pages = wikipedia_pages(people)
        report.check("no person name is a Wikipedia page", not pages, f"{len(people)} names, pages: {pages}")

    print(f"\n{len(report.rows) - report.failed} passed, {report.failed} failed")
    return 1 if report.failed else 0


if __name__ == "__main__":
    sys.exit(main())
