"""gthb's summary commands against gh on the same questions: calls, GitHub requests, seconds.

usage: GTHB_JS=/abs/github-cli/dist/bin/gthb.js GTHB_PROFILE=<profile> python3 measure.py

gh runs on its own sign-in, gthb on the named profile. Each gthb request is counted by count-fetch.mjs. Answers on
public repositories are saved; on the owner's repository and account only totals are kept, never the rows.
"""

import csv
import json
import os
import statistics
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
COUNT_FETCH = HERE.parent.parent / "gthb-usability" / "scripts" / "graphql-sync" / "count-fetch.mjs"
DATA = HERE.parent / "data"
RUNS_CSV = DATA / "runs.csv"
ANSWERS = DATA / "answers"
FETCH_LOG = DATA / "fetch.log"

GTHB_JS = os.environ["GTHB_JS"]
PROFILE = os.environ["GTHB_PROFILE"]
PUBLIC = "tj/commander.js"
OWN = "leemour/brazecli"
LOGIN = "leemour"
STATS_SINCE = "2026-06-01"
STALE_BEFORE = "2026-06-08"
FORCE_SINCE = "2026-06-01"
ACTIVITY_SINCE = "2026-11-22"
ROUNDS = 3

rows = []
CURRENT = {"round": 1}


def run(question, tool, args, keep):
  if FETCH_LOG.exists():
    FETCH_LOG.unlink()
  env = dict(os.environ, NO_COLOR="1", GTHB_NO_UPDATE_CHECK="1")
  if tool == "gthb":
    env["FETCH_LOG"] = str(FETCH_LOG)
    env["NODE_OPTIONS"] = f"--import {COUNT_FETCH}"
    command = ["node", GTHB_JS, PROFILE, *args, "--json"]
  else:
    command = ["gh", *args]
  start = time.monotonic()
  done = subprocess.run(command, capture_output=True, text=True, env=env, stdin=subprocess.DEVNULL)
  seconds = time.monotonic() - start
  requests = len(FETCH_LOG.read_text().splitlines()) if tool == "gthb" and FETCH_LOG.exists() else 1
  rows.append({"round": CURRENT["round"], "question": question, "tool": tool, "exit": done.returncode, "seconds": round(seconds, 2),
               "requests": requests, "bytes": len(done.stdout.encode()), "command": " ".join(args) if keep else "(owner data)"})
  if done.returncode != 0:
    print(f"{question} {tool} exit {done.returncode}: {done.stderr[:300] if keep else '(owner data)'}", file=sys.stderr)
  answer = json.loads(done.stdout) if done.stdout.strip().startswith(("{", "[")) else None
  if tool == "gthb" and isinstance(answer, dict):
    return {**answer.get("item", {}), "_meta": answer.get("meta"), "_missing": answer.get("missing")}
  return answer


def gh_graphql(question, query, keep=True, **variables):
  args = ["api", "graphql", "-f", f"query={query}"]
  for name, value in variables.items():
    args += ["-f", f"{name}={value}"]
  return run(question, "gh", args, keep)


def save(name, value):
  ANSWERS.mkdir(parents=True, exist_ok=True)
  (ANSWERS / f"{name}.json").write_text(json.dumps(value, indent=1) + "\n")


def hours(a, b):
  return (datetime.fromisoformat(b.replace("Z", "+00:00")) - datetime.fromisoformat(a.replace("Z", "+00:00"))).total_seconds() / 3600


def stale_branches():
  gthb = run("Q1 stale branches", "gthb", ["repos", "branches", PUBLIC, "--before-time", STALE_BEFORE], True)
  query = """query($owner:String!,$name:String!){repository(owner:$owner,name:$name){refs(refPrefix:"refs/heads/",first:100){
nodes{name target{... on Commit{committedDate}} compare(headRef:"HEAD"){aheadBy behindBy}
associatedPullRequests(first:1,states:MERGED){nodes{number mergedAt}}}}}}"""
  owner, name = PUBLIC.split("/")
  gh = gh_graphql("Q1 stale branches", query, owner=owner, name=name)
  save("q1-gthb", gthb)
  save("q1-gh", gh)
  stale = [n["name"] for n in gh["data"]["repository"]["refs"]["nodes"] if n["target"]["committedDate"] < STALE_BEFORE]
  print("Q1 stale: gh", len(stale), "gthb", len((gthb or {}).get("branches", [])))


def unmerged_branches():
  gthb = run("Q1b unmerged branches (own repo)", "gthb", ["repos", "branches", OWN, "--unmerged"], False)
  names = run("Q1b unmerged branches (own repo)", "gh", ["api", f"repos/{OWN}/branches?per_page=100", "-q", "[.[].name]"], False)
  default = run("Q1b unmerged branches (own repo)", "gh", ["api", f"repos/{OWN}", "-q", "{d:.default_branch}"], False)["d"]
  unmerged = 0
  for branch in [n for n in names if n != default]:
    compare = run("Q1b unmerged branches (own repo)", "gh", ["api", f"repos/{OWN}/compare/{default}...{branch}", "-q",
                  "{a:.ahead_by,t:.commits[-1].commit.committer.date}"], False)
    if not compare["a"]:
      continue
    pulls = run("Q1b unmerged branches (own repo)", "gh", ["pr", "list", "-R", OWN, "--head", branch, "--state", "merged",
                "--json", "mergedAt"], False)
    if not any(p["mergedAt"] >= compare["t"] for p in pulls):
      unmerged += 1
  print("Q1b unmerged: gh", unmerged, "gthb", (gthb or {}).get("counts", {}).get("unmerged"))


def force_pushes():
  gthb = run("Q2 force pushes (own repo)", "gthb", ["repos", "force-pushes", OWN, "--since", FORCE_SINCE], False)
  pushes = run("Q2 force pushes (own repo)", "gh", ["api", f"repos/{OWN}/activity?activity_type=force_push&per_page=100",
               "-q", "[.[] | select(.timestamp >= \"" + FORCE_SINCE + "\") | {before, after}]"], False)
  dropped = 0
  for push in pushes:
    compare = run("Q2 force pushes (own repo)", "gh", ["api", f"repos/{OWN}/compare/{push['after']}...{push['before']}",
                  "-q", "{a:.ahead_by}"], False)
    dropped += (compare or {}).get("a") or 0
  ours = sum(p.get("dropped_count") or 0 for p in (gthb or {}).get("force_pushes", []))
  print("Q2 pushes: gh", len(pushes), "gthb", len((gthb or {}).get("force_pushes", [])), "dropped: gh", dropped, "gthb", ours)


def stats():
  gthb = run("Q3 repository numbers", "gthb", ["repos", "stats", PUBLIC, "--since", STATS_SINCE], True)
  save("q3-gthb", gthb)
  run("Q3 repository numbers", "gh", ["pr", "list", "-R", PUBLIC, "--state", "open", "--limit", "200", "--json", "number,createdAt"], True)
  query = """query($q:String!,$c:String){search(query:$q,type:ISSUE,first:50,after:$c){pageInfo{hasNextPage endCursor}
nodes{... on PullRequest{number createdAt mergedAt author{login} reviews(first:50){nodes{author{login} submittedAt}}}}}}"""
  merged, cursor = [], None
  while True:
    extra = {"c": cursor} if cursor else {}
    page = gh_graphql("Q3 repository numbers", query, q=f"repo:{PUBLIC} is:pr is:merged merged:>={STATS_SINCE}", **extra)
    merged += page["data"]["search"]["nodes"]
    if not page["data"]["search"]["pageInfo"]["hasNextPage"]:
      break
    cursor = page["data"]["search"]["pageInfo"]["endCursor"]
  issues = gh_graphql("Q3 repository numbers", "query($q:String!){search(query:$q,type:ISSUE,first:1){issueCount}}",
                      q=f"repo:{PUBLIC} is:issue closed:>={STATS_SINCE}")
  run("Q3 repository numbers", "gh", ["api", f"repos/{PUBLIC}/actions/runs?branch=master&status=completed&per_page=100",
      "-q", ".total_count"], True)
  run("Q3 repository numbers", "gh", ["api", f"repos/{PUBLIC}/releases?per_page=30", "-q", "length"], True)
  merge_hours = [hours(p["createdAt"], p["mergedAt"]) for p in merged]
  item = (gthb or {}).get("pulls", {})
  print("Q3 merged: gh", len(merged), "median h", round(statistics.median(merge_hours), 1) if merge_hours else None,
        "| gthb", item.get("merged"), item.get("time_to_merge"))
  print("Q3 issues closed: gh", issues["data"]["search"]["issueCount"], "gthb", (gthb or {}).get("issues", {}).get("closed"))


def activity():
  gthb = run("Q4 one person's activity (own account)", "gthb", ["people", "activity", LOGIN, "--since", ACTIVITY_SINCE], False)
  counts = {}
  for name, q in [("opened", f"is:pr author:{LOGIN} user:{LOGIN} created:>={ACTIVITY_SINCE}"),
                  ("merged", f"is:pr author:{LOGIN} user:{LOGIN} merged:>={ACTIVITY_SINCE}"),
                  ("reviewed", f"is:pr reviewed-by:{LOGIN} user:{LOGIN} updated:>={ACTIVITY_SINCE}"),
                  ("issues", f"is:issue author:{LOGIN} user:{LOGIN} created:>={ACTIVITY_SINCE}")]:
    counts[name] = run("Q4 one person's activity (own account)", "gh",
                       ["api", "-X", "GET", "search/issues", "-f", f"q={q}", "-q", "{n:.total_count}"], False)["n"]
  counts["commits"] = run("Q4 one person's activity (own account)", "gh", ["api", "-X", "GET", "search/commits", "-f",
                          f"q=author:{LOGIN} user:{LOGIN} author-date:>={ACTIVITY_SINCE}", "-q", "{n:.total_count}"], False)["n"]
  ours = {name: ((gthb or {}).get(key) or {}).get("count") for name, key in [
    ("opened", "pulls_opened"), ("merged", "pulls_merged"), ("reviewed", "pulls_reviewed"),
    ("issues", "issues_opened"), ("commits", "commits")]}
  print("Q4 totals: gh", counts, "| gthb", ours)


def write():
  DATA.mkdir(parents=True, exist_ok=True)
  with RUNS_CSV.open("w", newline="") as out:
    writer = csv.DictWriter(out, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
  if FETCH_LOG.exists():
    FETCH_LOG.unlink()
  per_round = {}
  for row in rows:
    one = per_round.setdefault((row["question"], row["tool"], row["round"]), {"calls": 0, "requests": 0, "seconds": 0.0})
    one["calls"] += 1
    one["requests"] += row["requests"]
    one["seconds"] += row["seconds"]
  keys = sorted({(question, tool) for question, tool, _ in per_round}, key=lambda key: (key[0], key[1] != "gthb"))
  for question, tool in keys:
    runs = [one for (q, t, _), one in per_round.items() if (q, t) == (question, tool)]
    seconds = sorted(one["seconds"] for one in runs)
    print(f"{question:42} {tool:5} calls {runs[0]['calls']:3} requests {runs[0]['requests']:3} "
          f"seconds median {statistics.median(seconds):5.2f} (min {seconds[0]:.2f}, max {seconds[-1]:.2f})")


if __name__ == "__main__":
  print("runs:", RUNS_CSV.relative_to(HERE.parent), "at", datetime.now(timezone.utc).isoformat(timespec="seconds"))
  for number in range(1, ROUNDS + 1):
    CURRENT["round"] = number
    for step in (stale_branches, unmerged_branches, force_pushes, stats, activity):
      step()
  write()
