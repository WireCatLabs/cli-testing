"""Fetch every GitHub Actions job that WireCatLabs ran in the last N hours, for analyze.py.

python3 collect.py jobs.json [--hours 24] [--org WireCatLabs]

Needs `gh` signed in with read access to the organisation. One run of 24 hours costs about 1,100 API calls,
out of the 5,000 an hour that every session and agent shares. The output names private repositories and
their jobs, so keep it out of the repository and publish only what analyze.py prints.
"""

import argparse
import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

THREADS = 8


def gh(*args):
    result = subprocess.run(["gh", *args], check=True, capture_output=True, text=True)
    return result.stdout


def lines(path, jq):
    return [json.loads(line) for line in gh("api", "--paginate", path, "--jq", jq).splitlines() if line.strip()]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("out")
    parser.add_argument("--hours", type=int, default=24)
    parser.add_argument("--org", default="WireCatLabs")
    args = parser.parse_args()

    until = datetime.now(timezone.utc).replace(microsecond=0)
    since = (until - timedelta(hours=args.hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    repos = json.loads(gh("repo", "list", args.org, "--limit", "1000", "--json", "name,visibility"))

    def runs(repo):
        path = f"repos/{args.org}/{repo['name']}/actions/runs?created=>={since}&per_page=100"
        return [(repo["name"], run_id) for run_id in lines(path, ".workflow_runs[].id")]

    def jobs(item):
        repo, run_id = item
        path = f"repos/{args.org}/{repo}/actions/runs/{run_id}/jobs?per_page=100&filter=all"
        found = lines(path, ".jobs[]|{name,labels,started_at,completed_at,conclusion,created_at}")
        return [
            {"repo": repo, "name": j["name"], "labels": j.get("labels") or [], "start": j["started_at"],
             "end": j["completed_at"], "created": j.get("created_at")}
            for j in found
            if j.get("started_at") and j.get("completed_at") and j.get("conclusion") != "skipped"
        ]

    with ThreadPoolExecutor(THREADS) as pool:
        all_runs = [run for found in pool.map(runs, repos) for run in found]
        all_jobs = [job for found in pool.map(jobs, all_runs) for job in found]

    data = {
        "since": since,
        "until": until.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repos": [r["name"] for r in repos],
        "public_repos": [r["name"] for r in repos if r["visibility"] == "PUBLIC"],
        "runs": len(all_runs),
        "jobs": all_jobs,
    }
    with open(args.out, "w") as f:
        json.dump(data, f)
    print(f"{len(repos)} repositories, {len(all_runs)} runs, {len(all_jobs)} jobs -> {args.out}")


if __name__ == "__main__":
    main()
