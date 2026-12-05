# gthb's sync with nothing new: from 25 counted requests to 1

**Status: measured 2026-12-05 on the strict fake of GitHub, one run per cell; a live check on one public repository.**

## Why it was run

A `gthb sync` with nothing new still spent about 78 requests of GitHub's rate limit for two repositories
([github-cli#33](https://github.com/WireCatLabs/github-cli/issues/33)). It read each repository's record four times,
every list again in full, and the GraphQL page of pull requests every time. An agent that syncs before it answers
pays that on every question. The question: how much of it can a sync skip when nothing changed, with one read of the
repository record per run, ETags on lists (GitHub answers a 304, which does not count against the limit) and a cheap
probe before the pull request page? The answer decides whether a sync before every answer is affordable.

## Setup

- **Before:** github-cli `main` at `2fa90e4` (0.1.2).
- **After:** github-cli branch `feat/sync-estimate-etags`
  ([github-cli#45](https://github.com/WireCatLabs/github-cli/pull/45)).
- **Data:** the strict fake of GitHub in github-cli's tests (built from GitHub's API description, invented records):
  two repositories, `octo-org/app` with pull requests, commits, branches, tags, releases, an issue with a comment and
  a README, and `octo-org/docs` with no README.
- **Runs:** `repos add` both, a first `sync --json`, three more an hour apart with nothing new, then one after a pull
  request changed.
- **Counting:** [scripts/unchanged-sync/measure.test.ts](scripts/unchanged-sync/measure.test.ts) wraps the fake's
  `fetch` and counts each answer by operation and status. Copy it into github-cli's `src/` and run
  `pnpm vitest run src/measure.test.ts --silent=false`.
- **Counted** means a REST answer that is not a 304. GraphQL requests are counted apart: they spend GitHub's GraphQL
  points, not the REST limit.

## Results

| Run | Before: all, 304, GraphQL, counted REST | After: all, 304, GraphQL, counted REST |
| --- | --- | --- |
| First sync | 67, 2, 2, 63 | 59, 11, 4, 44 |
| Nothing new (steady) | 32, 5, 2, 25 | 26, 25, 0, 1 |
| One pull request changed | not measured | 27, 24, 1, 2 |

The 25 counted requests of the unchanged sync before: 4 reads of the repository record, 10 tracker lists (labels,
milestones, assignees, issues, comments), 1 README, 8 branch and tag lists and 2 release lists. After, only the 404
of `octo-org/docs`, which has no README, is counted.

The first sync after the change spends 2 more GraphQL requests: before a repository's first code sync, gthb counts
its pull requests to estimate the time ([github-cli#18](https://github.com/WireCatLabs/github-cli/issues/18)).

The steady state comes on the third sync with nothing new. The two syncs before it still read the issue and comment
feeds and the pull request list once more, because each sync reads back a short overlap before its cursor:

| Sync with nothing new | Counted REST after |
| --- | --- |
| 1st | 7 |
| 2nd | 3 |
| 3rd and later | 1 |

## Live check on GitHub

The fake honours `If-None-Match` as GitHub's docs describe it; whether GitHub itself answers gthb's ETags with 304 was
checked once. github-cli's release live check ([scripts/live.sh](https://github.com/WireCatLabs/github-cli/blob/main/scripts/live.sh),
run by `bin/live`) now syncs twice in a fresh store with a read-only test token. It ran on
[leemour/brazecli](https://github.com/leemour/brazecli) (public, 49 pull requests) at github-cli `56ecbbc`, with
[scripts/unchanged-sync/count-fetch.mjs](scripts/unchanged-sync/count-fetch.mjs) preloaded:

| Sync | Requests | 304 | GraphQL | Counted REST |
| --- | --- | --- | --- | --- |
| First | 31 | 5 | 3 | 23 |
| Second, right after | 20 | 10 | 0 | 10 |

GitHub answered 304 for the repository record, the README, labels, milestones, assignees, branches, tags and
releases. Of the 10 counted requests on the second sync, 7 walk commits further back (the code sync deepens its commit
history by 30 days a sync, up to 90 days) and 3 are the issue, comment and pull request reads of the cursor overlap
described above. A steady state on GitHub was not reached in this check.

## What it showed

- **An unchanged sync of two repositories: 25 counted requests to 1, and no GraphQL page.** 25 of its 26 requests are
  answered with a free 304.
- **One changed pull request costs 1 counted probe and 1 GraphQL page**, not the whole list.
- **The wall time barely drops.** Each 304 still waits for gthb's own pace of 60 requests a minute, so 26 requests
  take about as long as before. Fewer requests, not fewer round trips.

## Not measured

- The "about 78" of the issue came from the owner's two private repositories on 0.1.1, before the GraphQL code sync;
  the before column here is 0.1.2 on the fake.
- Repositories with many pull requests: the probe reads one pull request, so the count does not grow with them, but
  that was not run.
- Whether every new review or comment moves a pull request's `updated_at` on GitHub, which the probe relies on. It
  was not checked here.
- Wall time, and GraphQL points.
