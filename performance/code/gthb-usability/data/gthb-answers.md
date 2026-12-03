# gthb answers — tj/commander.js (2026-12-03)

Tool: gthb 0.1.0 (local build), profile `ux`, plus `wcat search all` as the skill says. Commands are logged one per
row in [gthb-log.csv](gthb-log.csv).
Verification: unauthenticated GitHub REST search and timeline calls (curl), not gh.

Important context: the sync never finished its pull request / commit / release phase (see "Sync"), so every PR,
review, commit and release answer came from the live `api` group. The skill says that is the intended path anyway.

## Sync

| Run | Command | Seconds | Result |
|---|---|---|---|
| 1 | `sync --json` | killed at 280 | Issues (1,173) and comments (5,006) finished in about 4 min, then a silent "code" phase. No output, no progress, exit 124 lost the summary. |
| 2 | `sync --json` | killed at 170 | Issue/comment part took 3 s (6 requests, from `runs list`), then the silent code phase again. |
| 3 | `sync --json --max-pages 5` | 5.4 | Clean partial answer: `complete:false`, `stopped:"requests"`, `next` command. Shows code backfill 0 of 1,607. |
| 4 | `sync --json --max-pages 200` | 206 | 197 requests, 211 saved, code remaining 1,568. `state:"complete"` next to `complete:false`. No `next` hint. |
| 5 | `sync --json --max-pages 260` | see report | |

Estimate: at about 1 request per second and at least 1,568 code tasks left, a first full sync of one mid-size repo
takes 30+ minutes. Incremental issue/comment sync with nothing new: 3–5 s, 2–6 requests.

## Answers

| Q | Answer | Correct? | Cmds to answer | Failed | Bytes read | Seconds | One command that would do it |
|---|---|---|---|---|---|---|---|
| 1 | One open bug: #2603 `parse()` gets argv wrong with ELECTRON_RUN_AS_NODE | yes (GitHub search: 1, #2603) | 1 (`issues list type:unstarted label:bug --compact`) | 0 | 96 (compact) / 3,993 (json) | 0.7 | already one, if `--compact` were the default for agents |
| 2 | #806 "Async typescript functions as actions" (14 comments, closed 2020); related #1681, #1898, #1410, #1128 | plausible (GitHub search ranks #2507, #1849, #2393 first; there is no single canonical issue) | 3 | 0 | ~51,000 | 3.0 | `issues search` with issue numbers on comment hits and a sane default size |
| 3 | Issues: #2690 opened and closed 11-19, #2613 closed 11-23, #2645 new comment 11-30. PRs merged: #2701 (12-02), #2700 and #2694 (12-01), #2692 (11-27). Opened: #2693 (open). Closed unmerged: #2691, #2695–#2699 (Dependabot) | yes (issues verified) | 4 | 4 (no date field, no `--since`, `repos-pulls-list` from `--help` does not exist, 251 KB answer) | ~300,000 | 10 | a store `activity --since 14d` across issues and PRs |
| 4 | #2701 (merged 12-02): abetomo APPROVED with "👍"; no inline comments | yes | 2 (`api pulls list`, `api pulls list-reviews`) | 0 | ~4,000 | 5.8 | `prs show <n>` with reviews, from the store |
| 5 | #2653, #2636, #2630, #2544, #2536, #2486, #2489, #2464, #2482, #2405 (newest first, PR numbers taken from commit messages) | yes for master; open PRs not checked | 1 (`api repos list-commits --path lib/command.js`) | 0 | 3,689 | 2.7 | same, plus PR numbers as a field |
| 6 | v15.1.0, 2026-11-07: fixes #2544, #2615, #2630, #2636, #2637, #2653; changes #2646, #2661; deprecations #2561, #2660 | yes | 1 (`api repos get-latest-release --json=…`) | 0 | 1,054 (3,020 raw) | 1.9 | `repos show` (it says releases are synced but "does not read them yet") |
| 7 | #2613 "declarative command enablement", closed 11-23. Asked for per-distribution command enable/disable; shadowspawn suggested conditional registration; another user suggested tree-shaking; closed by shadowspawn as stale and not core to Commander | yes (closed 2026-11-23, state_reason completed) | 2 | 0 | ~7,000 | 2.3 | `issues context` that names commenters by login |
| 8 | Issues #2683, #2346, #2549, #2603, #2583 and PR #2693 | yes (GitHub search: 6, same numbers) | 2 (store + api) | 0 | 775 | 3.4 | `issues list assignee:none` that includes PRs |
| 9 | "node.js command-line interfaces made easy", JavaScript, default branch `master` | yes | 1 (`repos show`) | 0 | 515 | 0.6 | already one |
| 10 | Yes: PR #2653 "Fix option source masking…" (merged 2026-10-19) fixes #2651 (newest closed `bug`), released in v15.1.0 | yes (PR body "Fixes: #2651") | 5 | 1 (timeline via gthb drops the cross-reference events) | ~23,000 | 8 | `issues context` listing the PRs that reference or close it |
| 11 | 12 milestones (v2.5.0 … v14.0.0), all closed; nothing open in them | yes | 2 | 0 | ~5,200 | 2.9 | `milestones list` with state and open/closed counts |
| 12 | Since 2026-11-03: #2701, #2700, #2682, #2677 on develop, plus 2 merge commits on release/16.x (#2694). The default-branch query alone shows only #2677 | yes after 4 calls; first call was incomplete | 4 | 1 (default branch only, no warning) | 2,680 | 8.6 | `commits list --author x --since 30d --all-branches` from the store |
| 13 | Local: 168 hits (issues + comments, 2 pages, 280 KB); live: 157 issues, 63 PRs, 13 commits | partial: needed 3 different commands, the local and live sets differ, and wcat showed only 10 | 6 | 2 (HTTP 422 without reason, suggested next-page command returns 0) | ~300,000 | 12 | `wcat search all` covering PRs and commits with a total |
| 14 | 2 (#2424 on 2026-02-07, #2340 on 2026-01-13) | yes (GitHub search: 2) | 1 (+ jq) | 0 | 36,966 | 0.7 | `issues list type:canceled closed:>=2026-01-01 --count` |

Answered: 14 of 14, 12 cleanly correct, Q2 plausible, Q13 partial. 7 of 14 needed the live `api` group because PRs,
reviews, commits and releases are not readable from the store.

Run 5: `sync --json --max-pages 260` took 274 s: 257 requests, 348 saved, 2 tasks failed (no reason), code remaining
1,517 of 1,607. Remaining drops about 50 per 250 requests, so the rest needs roughly 7,500 requests, about 2 hours.
After about 700 code requests, even the newest PR (#2693) is not findable with `wcat search all`. `status` says
`state: complete` the whole time.
