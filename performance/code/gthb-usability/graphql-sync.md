# gthb's first code sync: REST per pull request against GraphQL, 25 pull requests a request

**Status: measured 2026-12-05, one run per cell, two public repositories.**

## Why it was run

The owner's first `gthb sync` of two private repositories (107 pull requests) took about 21 minutes over 3 runs and
719 requests, and said nothing while it ran
([github-cli#18](https://github.com/WireCatLabs/github-cli/issues/18)). gthb 0.1.1 reads each pull request's files,
commits, reviews, line comments and conversation comments with 5 REST requests, and paces itself at 60 requests a
minute. The question: how much does reading pull requests through GitHub's GraphQL API, 25 with their parts in one
request, save on a first sync? The answer decides whether code history can be synced by default for every chosen
repository (owner, 2026-12-05).

## Setup

- **Repositories:** [leemour/brazecli](https://github.com/leemour/brazecli) (49 pull requests) and
  [tj/commander.js](https://github.com/tj/commander.js) (1,504 pull requests at the time), both public.
- **Before:** `@wirecat/github-cli` 0.1.1 from npm.
- **After:** github-cli branch `feat/graphql-sync` at `6d1accc`
  ([github-cli#43](https://github.com/WireCatLabs/github-cli/pull/43)) on cli-core 3.14.3 plus
  [cli-core#3749](https://github.com/WireCatLabs/cli-core/pull/3749). The review fixes after that commit change no
  request on these runs' path.
- **Each cell:** a fresh profile and store in a moved home (`DBUS_SESSION_BUS_ADDRESS=disabled:`, file credentials),
  a fine-grained read-only test token, `repos add <repo>`, then `sync --json` once with gthb's default run budget.
  brazecli was run until `complete: true` (up to 6 runs; one was enough each time).
- **Counting:** [scripts/graphql-sync/measure-sync.mjs](scripts/graphql-sync/measure-sync.mjs) preloads
  [count-fetch.mjs](scripts/graphql-sync/count-fetch.mjs) into gthb, which logs one line per request to
  `api.github.com` (method, path, status; no query, no headers). The rate-limit columns in the CSV are not used: other
  runs shared the token's hourly window, and it reset during one run.
- **Machine:** Linux, Node 24.19, Madrid residential connection.
- **Command:** `node measure-sync.mjs <before|after> <path to gthb.js> <owner/repo> <max runs>`.
- **Raw rows:** [data/graphql-sync/runs.csv](data/graphql-sync/runs.csv).

## Results

The requests cover the whole `sync`: issues and READMEs first, then the code sync.

| Repository | Version | Wall | REST requests | GraphQL requests | Ended |
| --- | --- | --- | --- | --- | --- |
| brazecli, 49 PRs | 0.1.1 | 275 s | 279 | 0 | complete |
| brazecli, 49 PRs | GraphQL | 32 s | 33 | 2 | complete |
| commander.js, 1,504 PRs | 0.1.1 | 617 s | 611 | 0 | stopped at its budget, 68 of 1,504 PRs read |
| commander.js, 1,504 PRs | GraphQL | 702 s | 437 | 61 | complete, all 1,504 PRs read |

What the stores held after the run:

| | commander.js 0.1.1 | commander.js GraphQL | brazecli 0.1.1 | brazecli GraphQL |
| --- | --- | --- | --- | --- |
| Pull requests | 1,504 | 1,504 | 49 | 49 |
| Pull requests with their files | 68 | 1,482 | 49 | 49 |
| Reviews | 43 | 1,556 | 0 | 0 |
| Comments | 91 | 3,962 | 1 | 1 |
| Pull request reads left in the queue | 1,437 | 0 | 0 | 0 |

brazecli's stores match row for row (607 file rows, 115 pull request commits), except one commit file list: the new
sync skips the files of a commit a pull request already covers, by design.

## What it showed

- **brazecli: about 8.7 times faster, 8 times fewer requests** (275 s and 279 requests against 32 s and 35).
- **commander.js: one run finishes what 0.1.1 could not.** 0.1.1 read 68 pull requests in its run and left 1,437 in
  the queue: at 5 requests each, about 7,200 more requests, about 2 hours at 60 a minute, and more than one hour's
  5,000 REST requests. The GraphQL sync read all 1,504 in 61 requests.
- The run's time is now mostly elsewhere: of commander.js's 437 REST requests, 168 read issue comments and 135 walk
  commits.

## Not measured

- A second, unchanged sync (still about 78 requests for 2 repositories in 0.1.1,
  [github-cli#33](https://github.com/WireCatLabs/github-cli/issues/33)); not changed here.
- Repositories with many renamed files or pull requests over 100 files, whose files still come from REST.
- GraphQL points: by GitHub's [formula](https://docs.github.com/en/graphql/overview/rate-limits-and-query-limits-for-the-graphql-api)
  a page costs 14, so about 850 of the hour's 5,000 for commander.js; the token's own counter was not usable here.
- One run per cell: wall times vary with the network and GitHub's load.
