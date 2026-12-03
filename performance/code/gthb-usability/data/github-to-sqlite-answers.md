# github-to-sqlite 2.9.1 (uvx) answers, 2026-12-03

Ran for real: `gts.mjs` sets `GITHUB_TOKEN` from `gh auth token` in process memory only (the tool reads that
variable; checked with `get /rate_limit`: limit 5000). Log: `github-to-sqlite-log.csv` (one CORRECTION row: my zsh
loop error, not the tool). DB: `commander.db` (29.9 MB).

Setup: `uvx` install 1.6 s, no sign-in beyond the token. Sync (sequential, measured by the shared rate counter, so
request counts are approximate):

| Sync step | Seconds | Requests (approx) | Rows |
|---|---|---|---|
| issues (issues + PRs) | 81.5 | 88 | 2667 (1173 issues, 1494 PRs) |
| pull-requests | 61.1 | 60 | 1502 |
| releases | 2.0 | 4 | 89 |
| commits (default branch only) | 31.5 | 53 | 1566 |
| repos -r --readme | 1.5 | 3 | 1 |
| issue-comments (all) | 158.3 | 241 | 8284 |
| **Total** | **~336 s (5.6 min)** | **~450** | |

Not synced at all: reviews, PR files, timelines/linked PRs, other branches, all milestones (only those on issues).

| Q | Answer | Correct | Cmds | Failed | Bytes | Sec | Notes |
|---|---|---|---|---|---|---|---|
| 1 | #2603 | yes | 1 (+schema look) | 0 | 82 | 0.03 | needs the `issues_labels` join |
| 2 | #806, PR #1118 | yes | 1 | 0 | 0.8K | 0.04 | FTS + order by comments |
| 3 | same 13 items as truth | yes | 2 | 1 (join on id: merged_at empty) | 2.6K | 0.04 | PR and issue ids differ; join on number |
| 4 | #2701, abetomo APPROVED | yes | 2 | 0 | 2.2K | 1.0 | reviews only via `github-to-sqlite get` (live API, pretty JSON) |
| 5 | master commits touching the file | partial | 1 | 0 | **57.9K** | 0.7 | no file data in db; `get` returns full commit JSON with patches |
| 6 | v15.1.0 + notes | yes | 1 | 0 | 0.8K | 0.01 | |
| 7 | #2613 + 3 comments | yes | 2 | 0 | 4.5K | 0.02 | |
| 8 | 5 issues + PR #2693 | yes | 1 | 0 | 0.5K | 0.01 | single `assignee` column; multi-assignee would be wrong |
| 9 | master + description | yes | 1 | 0 | 71 | 0.01 | |
| 10 | #2651 -> #2653 merged | yes | 2 | 1 (`base` is a sha, json_extract failed) | 0.6K | 0.03 | found via PR body "Fixes: #2651" |
| 11 | 11 milestones all closed | yes (11 of 12 listed) | 1 | 0 | 0.2K | 0.01 | empty v2.21.0 not saved |
| 12 | only #2677 | no (partial) | 1 | 0 | 0.1K | 0.01 | commits synced from default branch only |
| 13 | 36 issues / 27 PRs / 7 commits (75/38 with comments) | partial | 2 | 0 | 55 | 0.07 | FTS on title+body, no stemming |
| 14 | 2: #2340, #2424 | yes | 1 | 0 | 0.2K | 0.02 | |

## Findings
- After the 5.6-minute sync, every query is 0.01-0.07 s and under 5 KB: the fastest and smallest answers.
- The agent must first learn the schema (≈4-7 KB of `.tables`/`pragma` output) and avoid join traps (ids, `base`).
- Data is a snapshot: stale until re-synced; branch-blind; no reviews or files.
