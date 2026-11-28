# GitHub Actions load across WireCatLabs

<!-- cspell:words bitrix -->

Measured 2026-11-28 over the 24 hours before 16:38 UTC, on every repository in the organisation.

## Why we ran it

Work felt slow, and the first suspect was CI. WireCatLabs is on the GitHub Free plan. Free runs at most 20 jobs at
once across the whole organisation, and at most 5 of them on macOS
([GitHub docs, Actions limits](https://docs.github.com/en/actions/reference/limits)).

The question: is the 20-job cap the bottleneck? If it is, there are two ways out.

- **GitHub Team.** $4 per user per month, 60 jobs at once (the same docs page).
- **A self-hosted runner.** A rented Hetzner AX102 (16 cores, 128 GB, €259 a month) runs about 12 to 16 jobs at once.
  An AX42 (8 cores, 64 GB, €99 a month) runs about 6 to 8.

The decision (owner, 2026-11-28): change nothing now. CI is not the bottleneck. Keep measuring, with the trend table
below.

What slowed us instead:

- Automated pull requests waited unmerged after their checks passed. A rule to wait for the checks in the foreground
  and then merge fixed it on 2026-11-28.
- The GitHub API limit of 5,000 calls an hour for a signed-in user
  ([GitHub docs, REST rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)),
  shared by every session on one account.
- A full disk on the development machine.

### The CI changes this comes after

[cli-core #3386](https://github.com/WireCatLabs/cli-core/issues/3386) profiled 200 cli-core runs. Before these
changes, a typical pull request cost about 31.6 runner minutes and about 9.1 minutes of wall clock. The changes that
acted on it:

- [cli-core #3391](https://github.com/WireCatLabs/cli-core/pull/3391) (2026-11-26): test shards split by weight, a
  short path for docs-only pull requests, fewer builds.
- [cli-core #3399](https://github.com/WireCatLabs/cli-core/pull/3399) (2026-11-26): a merge queue on main.
- [cli-base #729](https://github.com/WireCatLabs/cli-base/pull/729) (2026-11-26): a `secrets` input for the shared
  node-ci workflow, so a repository can scan for secrets once.
- [cli-core #3419](https://github.com/WireCatLabs/cli-core/pull/3419) (2026-11-27): each check in one place, the old
  runtimes in one job, no CodeQL for C.
- [cli-core #3420](https://github.com/WireCatLabs/cli-core/pull/3420) (2026-11-27): a queue run tests only what the
  merge with a newer main can change.
- [cli-core #3421](https://github.com/WireCatLabs/cli-core/pull/3421) (2026-11-28, inside the window): the release
  fails when the install grows past a ceiling.
- [cli-core #3448](https://github.com/WireCatLabs/cli-core/pull/3448) (2026-11-28, merged 20 minutes after the window):
  the retired macos-14 runner is gone.

The [cli-core GitHub Actions page](../../ci/github-actions/README.md) measures what #3391 saved per pull request.

## Setup

- **Window.** 2026-11-27 16:38:33 UTC to 2026-11-28 16:38:33 UTC. A weekday with heavy automated work.
- **Repositories.** All 35 in WireCatLabs at the time. 32 are public. Public repositories get the standard runner:
  4 CPUs, 16 GB of memory, 14 GB of SSD on Linux and Windows
  ([GitHub docs, GitHub-hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)).
  The 3 private repositories are counted, but their names and job names are folded into "other".
- **Collect.** [`collect.py`](collect.py) lists every run created in the window (`gh api --paginate
  repos/WireCatLabs/<repo>/actions/runs?created=>=<since>`), then every job of each run
  (`.../runs/<id>/jobs?filter=all`), with 8 threads. Skipped jobs and jobs that never started are left out.
- **Analyse.** [`analyze.py`](analyze.py) reads that file and prints the tables below and the trend row.
  - The runner OS comes from the job's labels: "mac" is macOS, "win" is Windows, anything else is Linux.
  - Jobs at once come from a sweep over every start and end time.
  - Queue wait is `started_at` minus `created_at`.
  - A job name is cut before " (", so the matrix legs of one job add up.
  - 30 jobs were left out because a re-run attempt lists the jobs it kept from the first attempt again, with the same
    times. 9 more were left out because they end before they start.
  - 394 jobs last 0 seconds. They count as jobs, but add no minutes. Most of them look like checks that report a result
    already proven on the same commit.
- **This first row.** It was collected before `collect.py` saved each repository's visibility. The visibility was
  added from `gh repo list` afterwards. The repository `cli-memo` has since been renamed `wirecat`, and is shown
  under its new name.
- **Output.** [`summary-2026-11-28.json`](summary-2026-11-28.json). The raw job list names the private repositories,
  so it is not committed.

## Results

1,083 runs and 3,940 jobs in 24 hours.

| OS | jobs | job-min | p50 min | p90 min | max min |
|---|---|---|---|---|---|
| Linux | 3,786 | 2,846 | 0.3 | 1.4 | 12 |
| macOS | 61 | 71 | 1.0 | 2.0 | 4 |
| Windows | 93 | 201 | 1.8 | 3.5 | 15 |

| jobs counted | peak at once | average at once | hours at 15 or more | hours at 20 or more |
|---|---|---|---|---|
| all | 25 | 2.2 | 1.5 | 0.6 |
| Linux only | 21 | 2.0 | 1.1 | 0.3 |

| queue wait | p50 | p90 | p99 | max |
|---|---|---|---|---|
| minutes | 0.0 | 0.6 | 2.2 | 4 |

| repository | job-min |
|---|---|
| cli-core | 1,638 |
| wirecat-desktop | 222 |
| bitrix24-cli | 173 |
| cli-template | 88 |
| cli-base | 86 |
| wirecat | 77 |
| cli-docs | 67 |
| notion-cli | 63 |
| other | 704 |

| Linux job | job-min |
|---|---|
| validation / ci / check | 625 |
| validation / ci / test | 591 |
| validation / parity / downstream | 257 |
| standards | 153 |
| validation / ci / bun | 143 |
| validation / node-22 | 119 |
| bundle | 72 |
| validation / old-runtimes | 67 |
| other | 819 |

## What it showed

- **The cap was reached for about 0.6 hours in the day.** Exactly 20 jobs ran for 35 minutes of that time.
- **The peak of 25 is above the documented cap of 20.** All the time above 20 adds up to about one minute. The API's
  times are whole seconds and likely include the runner's set-up and clean-up, so jobs that hand over a runner can
  overlap on paper. We read it as "at the cap", not as more than 20 jobs running.
- **Jobs did not wait long.** Half started at once. 9 in 10 waited under a minute. The longest wait was 4 minutes.
- **On average about 2 jobs ran at once**, a tenth of the cap.
- **cli-core is about 53% of all job-minutes**, and its `ci / check` and `ci / test` jobs are the two largest lines.
  Any further cut in CI time starts there.

A bigger plan or an own runner would remove waits of under a minute on less than an hour a day. That is not worth
$4 a user or €99 to €259 a month today.

## What was not measured

- One day only. A weekday with heavy automated work, so likely a busy day, but not proven to be the busiest.
- When the GitHub API limit was hit, and what it delayed.
- The wall time of a pull request from push to merge.
- Time a pull request spent in the merge queue.

## Trend

One row per measurement. The first row is this page.

| date | runs | jobs | job-min Linux | job-min macOS | job-min Windows | peak at once | h at 20 or more | queue p90 min | queue p99 min |
|---|---|---|---|---|---|---|---|---|---|
| 2026-11-28 | 1083 | 3940 | 2846 | 71 | 201 | 25 | 0.6 | 0.6 | 2.2 |

## When to revisit the decision

Look at a bigger plan or an own runner again (the owner's decision NEED-2950) when, on two measurements in a row:

- the queue wait p90 is over 5 minutes, or
- more than 2 hours a day are at 20 jobs or more.

## How to re-run

Monthly, or when CI feels slow. From this folder:

```sh
python3 collect.py /tmp/ci-jobs.json && python3 analyze.py /tmp/ci-jobs.json --summary summary-$(date +%F).json
```

The collector makes about 1,100 API calls for a day like this one, out of the 5,000 an hour the account shares. Add
the printed trend row to the table above, and commit the new summary. Do not commit `/tmp/ci-jobs.json`: it names the
private repositories.
