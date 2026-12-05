import json
import statistics
import subprocess
from collections import Counter
from datetime import datetime, timezone

REPO = "tj/commander.js"
SINCE = "2026-06-01"
NOW = datetime(2026, 12, 5, 2, 0, tzinfo=timezone.utc)


def gh(*args):
  return json.loads(subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout)


def ts(s):
  return datetime.fromisoformat(s.replace("Z", "+00:00"))


def pct(xs, p):
  xs = sorted(xs)
  if not xs:
    return None
  k = (len(xs) - 1) * p
  f = int(k)
  c = min(f + 1, len(xs) - 1)
  return xs[f] + (xs[c] - xs[f]) * (k - f)


def hours(xs):
  return {"n": len(xs), "median_h": round(statistics.median(xs), 1) if xs else None, "p90_h": round(pct(xs, 0.9), 1) if xs else None}


opens = gh("pr", "list", "-R", REPO, "--state", "open", "--limit", "200", "--json", "number,createdAt")
ages = sorted((NOW - ts(p["createdAt"])).days for p in opens)
buckets = Counter("<7d" if a < 7 else "7-30d" if a < 30 else "30-90d" if a < 90 else "90-365d" if a < 365 else ">1y" for a in ages)

q = """query($q:String!,$c:String){search(query:$q,type:ISSUE,first:50,after:$c){pageInfo{hasNextPage endCursor}
nodes{... on PullRequest{number createdAt mergedAt author{login} reviews(first:50){nodes{author{login} submittedAt state}}}}}}"""
prs, cursor = [], None
while True:
  args = ["api", "graphql", "-f", f"query={q}", "-f", f"q=repo:{REPO} is:pr is:merged created:>={SINCE}"]
  if cursor:
    args += ["-f", f"c={cursor}"]
  d = gh(*args)["data"]["search"]
  prs += d["nodes"]
  if not d["pageInfo"]["hasNextPage"]:
    break
  cursor = d["pageInfo"]["endCursor"]

merge_h, first_review_h, load = [], [], Counter()
for p in prs:
  merge_h.append((ts(p["mergedAt"]) - ts(p["createdAt"])).total_seconds() / 3600)
  revs = [r for r in p["reviews"]["nodes"] if r["author"] and r["author"]["login"] != (p["author"] or {}).get("login")]
  for r in revs:
    load[r["author"]["login"]] += 1
  if revs:
    first_review_h.append((min(ts(r["submittedAt"]) for r in revs) - ts(p["createdAt"])).total_seconds() / 3600)

iq = """query($q:String!,$c:String){search(query:$q,type:ISSUE,first:100,after:$c){pageInfo{hasNextPage endCursor}
nodes{... on Issue{number createdAt closedAt}}}}"""
issues, cursor = [], None
while True:
  args = ["api", "graphql", "-f", f"query={iq}", "-f", f"q=repo:{REPO} is:issue is:closed closed:>={SINCE}"]
  if cursor:
    args += ["-f", f"c={cursor}"]
  d = gh(*args)["data"]["search"]
  issues += d["nodes"]
  if not d["pageInfo"]["hasNextPage"]:
    break
  cursor = d["pageInfo"]["endCursor"]
close_h = [(ts(i["closedAt"]) - ts(i["createdAt"])).total_seconds() / 3600 for i in issues]

runs = gh("api", f"repos/{REPO}/actions/runs?branch=master&status=completed&per_page=100")["workflow_runs"]
concl = Counter(r["conclusion"] for r in runs)
runs_since = [r for r in runs if r["created_at"] >= SINCE]

rels = gh("api", f"repos/{REPO}/releases?per_page=30")
rel_dates = sorted(r["published_at"][:10] for r in rels if r["published_at"] and r["published_at"] >= "2026-01-01")
gaps = [(ts(b + "T00:00:00Z") - ts(a + "T00:00:00Z")).days for a, b in zip(rel_dates, rel_dates[1:])]

print(json.dumps({
  "open_prs": len(opens), "open_pr_age_days": ages, "open_pr_buckets": dict(buckets),
  "merged_prs_since": len(prs), "time_to_merge": hours(merge_h), "time_to_first_review": hours(first_review_h),
  "review_load": dict(load.most_common()), "issues_closed_since": len(issues), "issue_close": hours(close_h),
  "ci_master_last100": dict(concl), "ci_master_runs_since": len(runs_since),
  "ci_master_failure_since": sum(1 for r in runs_since if r["conclusion"] == "failure"),
  "releases_2026": rel_dates, "release_gap_days": gaps,
  "release_gap_median": statistics.median(gaps) if gaps else None,
}, indent=1))
