# cspell:words linux
"""Summarise a collect.py file: jobs and job-minutes per runner OS, jobs running at once, queue wait, top repos and jobs.

python3 analyze.py jobs.json [--summary summary.json]

Private repositories are folded into "other", so the output and the summary can be published.
It prints Markdown tables and the row for the trend table in README.md.
"""

import argparse
import json
from collections import defaultdict
from datetime import datetime

CAP = 20
BUSY = 15
TOP = 8


def ts(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def os_of(labels):
    text = " ".join(labels).lower()
    if "mac" in text:
        return "mac"
    if "win" in text:
        return "windows"
    return "linux"


def pct(values, p):
    ordered = sorted(values)
    if not ordered:
        return 0.0
    return ordered[min(len(ordered) - 1, int(p / 100 * len(ordered)))]


def concurrency(jobs, window):
    events = sorted([(j["s"], 1) for j in jobs] + [(j["e"], -1) for j in jobs], key=lambda x: (x[0], x[1]))
    running = peak = 0
    area = 0.0
    hours = {BUSY: 0.0, CAP: 0.0}
    last = None
    for at, step in events:
        if last is not None:
            span = at - last
            area += running * span
            for level in hours:
                if running >= level:
                    hours[level] += span
        running += step
        peak = max(peak, running)
        last = at
    return {
        "peak": peak,
        "average": round(area / window, 1),
        f"hours_at_{BUSY}": round(hours[BUSY] / 3600, 1),
        f"hours_at_{CAP}": round(hours[CAP] / 3600, 1),
    }


def ranked(totals):
    items = sorted(totals.items(), key=lambda kv: -kv[1])
    top = [(k, round(v)) for k, v in items if k != "other"][:TOP]
    rest = sum(v for k, v in items) - sum(v for _, v in top)
    return top + [("other", round(rest))]


def summarise(data):
    public = set(data["public_repos"])
    jobs = []
    seen = set()
    for raw in data["jobs"]:
        start, end = ts(raw["start"]), ts(raw["end"])
        # A re-run attempt lists the jobs it kept from the first attempt again, with the same times.
        key = (raw["repo"], raw["name"], raw["start"], raw["end"])
        if end < start or key in seen:
            continue
        seen.add(key)
        shown = raw["repo"] in public
        jobs.append({
            "repo": raw["repo"] if shown else "other",
            "name": raw["name"].split(" (")[0] if shown else "other",
            "os": os_of(raw["labels"]),
            "s": start,
            "e": end,
            "wait": max(0.0, start - ts(raw["created"])) / 60 if raw.get("created") else None,
        })
    window = ts(data["until"]) - ts(data["since"])
    by_os = {}
    for name in ("linux", "mac", "windows"):
        minutes = [(j["e"] - j["s"]) / 60 for j in jobs if j["os"] == name]
        by_os[name] = {
            "jobs": len(minutes),
            "job_min": round(sum(minutes)),
            "p50_min": round(pct(minutes, 50), 1),
            "p90_min": round(pct(minutes, 90), 1),
            "max_min": round(max(minutes, default=0)),
        }
    waits = [j["wait"] for j in jobs if j["wait"] is not None]
    per_repo = defaultdict(float)
    per_job = defaultdict(float)
    for j in jobs:
        minutes = (j["e"] - j["s"]) / 60
        per_repo[j["repo"]] += minutes
        if j["os"] == "linux":
            per_job[j["name"]] += minutes
    total = sum(per_repo.values())
    return {
        "since": data["since"],
        "until": data["until"],
        "repos": len(data["repos"]),
        "runs": data["runs"],
        "jobs": len(jobs),
        "jobs_dropped": len(data["jobs"]) - len(jobs),
        "os": by_os,
        "concurrency_all": concurrency(jobs, window),
        "concurrency_linux": concurrency([j for j in jobs if j["os"] == "linux"], window),
        "queue_min": {f"p{p}": round(pct(waits, p), 1) for p in (50, 90, 99)} | {"max": round(max(waits, default=0))},
        "job_min_by_repo": ranked(per_repo),
        "linux_job_min_by_job": ranked(per_job),
        "top_repo_share": round(100 * ranked(per_repo)[0][1] / total) if total else 0,
    }


def table(header, rows):
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    return "\n".join(lines)


def report(s):
    out = [f"Window {s['since']} to {s['until']}, {s['repos']} repositories, {s['runs']} runs, {s['jobs']} jobs.", ""]
    rows = [[k, v["jobs"], v["job_min"], v["p50_min"], v["p90_min"], v["max_min"]] for k, v in s["os"].items()]
    out += [table(["OS", "jobs", "job-min", "p50 min", "p90 min", "max min"], rows), ""]
    rows = [[scope, c["peak"], c["average"], c[f"hours_at_{BUSY}"], c[f"hours_at_{CAP}"]]
            for scope, c in (("all", s["concurrency_all"]), ("linux", s["concurrency_linux"]))]
    out += [table(["jobs", "peak at once", "average", f"h at >={BUSY}", f"h at >={CAP}"], rows), ""]
    q = s["queue_min"]
    out += [table(["queue wait", "p50", "p90", "p99", "max"], [["minutes", q["p50"], q["p90"], q["p99"], q["max"]]]), ""]
    out += [table(["repository", "job-min"], s["job_min_by_repo"]), ""]
    out += [table(["Linux job", "job-min"], s["linux_job_min_by_job"]), ""]
    o, c = s["os"], s["concurrency_all"]
    row = [s["until"][:10], s["runs"], s["jobs"], o["linux"]["job_min"], o["mac"]["job_min"], o["windows"]["job_min"],
           c["peak"], c[f"hours_at_{CAP}"], q["p90"], q["p99"]]
    out += ["Trend row:", "", "| " + " | ".join(str(x) for x in row) + " |"]
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("jobs")
    parser.add_argument("--summary")
    args = parser.parse_args()
    with open(args.jobs) as f:
        summary = summarise(json.load(f))
    if args.summary:
        with open(args.summary, "w") as f:
            json.dump(summary, f, indent=2)
            f.write("\n")
    print(report(summary))


if __name__ == "__main__":
    main()
