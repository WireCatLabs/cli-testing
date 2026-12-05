"""S3 repo metrics for tj/commander.js since 2026-06-01, computed from gthb's `api` group only.

usage: UX_WORK=<work folder> GTHB_JS=<github-cli dist/bin/gthb.js> python3 s3_gthb.py
Needs a gthb profile `me` signed in inside $UX_WORK/w (signin.mjs). Prints the metrics and the call count, bytes and
seconds it took.
"""

import json
import os
import statistics
import subprocess
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

L = os.environ.get("UX_WORK", os.getcwd())
W = f"{L}/w"
CLI = os.environ["GTHB_JS"]
SINCE = "2026-06-01"
NOW = datetime(2026, 12, 5, 2, 0, tzinfo=timezone.utc)
ENV = {
  **os.environ, "HOME": f"{W}/home", "GTHB_CONFIG_DIR": f"{W}/config", "GTHB_STATE_DIR": f"{W}/state",
  "GTHB_CACHE_DIR": f"{W}/cache", "GTHB_DATA_DIR": f"{W}/data", "MESSAGING_STORE": f"{W}/wirecat.db",
  "XDG_CONFIG_HOME": f"{W}/home/.config", "XDG_DATA_HOME": f"{W}/home/.local/share",
  "XDG_STATE_HOME": f"{W}/home/.local/state", "XDG_CACHE_HOME": f"{W}/home/.cache", "GTHB_NO_UPDATE_CHECK": "1",
  "NO_COLOR": "1", "DBUS_SESSION_BUS_ADDRESS": "disabled:",
}
stats = {"calls": 0, "bytes": 0, "failed": 0}


def g(*args):
  r = subprocess.run(["node", CLI, "me", "api", *args], env=ENV, capture_output=True, text=True)
  stats["calls"] += 1
  stats["bytes"] += len(r.stdout)
  if r.returncode != 0:
    stats["failed"] += 1
    raise RuntimeError(r.stderr[:300])
  return json.loads(r.stdout)["item"]


def ts(s):
  return datetime.fromisoformat(s.replace("Z", "+00:00"))


def summary(xs):
  xs = sorted(xs)
  if not xs:
    return None
  k = (len(xs) - 1) * 0.9
  f = int(k)
  c = min(f + 1, len(xs) - 1)
  return {"n": len(xs), "median_h": round(statistics.median(xs), 1), "p90_h": round(xs[f] + (xs[c] - xs[f]) * (k - f), 1)}


start = time.time()
base = ["--owner", "tj", "--repo", "commander.js"]
opens = g("pulls", "list", *base, "--state", "open", "--per-page", "100", "--json=number,created_at")
ages = sorted((NOW - ts(p["created_at"])).days for p in opens)

merged = g("search", "issues-and-pull-requests", "--q", f"repo:tj/commander.js is:pr is:merged created:>={SINCE}",
           "--per-page", "100", "--json=number,created_at,user.login,pull_request.merged_at")["items"]


def reviews(p):
  return p, g("pulls", "list-reviews", *base, "--pull-number", str(p["number"]), "--per-page", "100",
              "--json=user.login,submitted_at")


with ThreadPoolExecutor(5) as ex:
  revs = list(ex.map(reviews, merged))
merge_h, first_h, load = [], [], Counter()
for p, rs in revs:
  merge_h.append((ts(p["pull_request"]["merged_at"]) - ts(p["created_at"])).total_seconds() / 3600)
  rs = [r for r in rs if r.get("user") and r["user"]["login"] != p["user"]["login"] and r.get("submitted_at")]
  for r in rs:
    load[r["user"]["login"]] += 1
  if rs:
    first_h.append((min(ts(r["submitted_at"]) for r in rs) - ts(p["created_at"])).total_seconds() / 3600)

closed = g("search", "issues-and-pull-requests", "--q", f"repo:tj/commander.js is:issue is:closed closed:>={SINCE}",
           "--per-page", "100", "--json=created_at,closed_at")["items"]
close_h = [(ts(i["closed_at"]) - ts(i["created_at"])).total_seconds() / 3600 for i in closed]

runs = g("actions", "list-workflow-runs-for-repo", *base, "--branch", "master", "--status", "completed", "--per-page",
         "100", "--json=workflow_runs.conclusion,workflow_runs.created_at")["workflow_runs"]
since_runs = [r for r in runs if r["created_at"] >= SINCE]
rels = g("repos", "list-releases", *base, "--per-page", "30", "--json=published_at")
dates = sorted(r["published_at"][:10] for r in rels if r.get("published_at") and r["published_at"] >= "2026-01-01")

print(json.dumps({
  "open_pr_age_days": ages, "merged_prs_since": len(merged), "time_to_merge": summary(merge_h),
  "time_to_first_review": summary(first_h), "review_load": dict(load.most_common()),
  "issues_closed_since": len(closed), "issue_close": summary(close_h), "ci_runs_since": len(since_runs),
  "ci_failures_since": sum(1 for r in since_runs if r["conclusion"] == "failure"), "releases_2026": dates,
  "_calls": stats["calls"], "_failed": stats["failed"], "_bytes": stats["bytes"], "_seconds": round(time.time() - start, 1),
}, indent=1))
