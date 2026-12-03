# gh (GitHub CLI 2.96.0) answers, 2026-12-03

Setup: none (already installed and signed in). Log: `gh-log.csv` (includes verification commands; rows marked
CORRECTION fix an earlier row). "Cmds to answer" counts the user path only; bytes/seconds are totals of that path.
Truth: `truth.md`.

| Q | Answer | Correct | Cmds to answer | Failed attempts | Bytes | Sec | One command would need |
|---|---|---|---|---|---|---|---|
| 1 | #2603 (bug label); listed 6 open, #2645 unlabelled | yes | 1 (+1 label check) | 0 | 123 (+589) | 1.2 | already one |
| 2 | #806 -> PR #1118 parseAsync | yes | 2 | 1 (3-word AND search gave 0 rows) | 2.7K | 3.6 | `--sort comments` and OR of words |
| 3 | 11 PRs, 4 merged, 6 closed, 1 open; issues #2690, #2613 | yes | 1 (`gh search issues --include-prs --updated`) | 0 | 1.5K | 1.3 | already one, but needs --json/--jq to see merged vs closed |
| 4 | #2701, abetomo APPROVED "👍" | yes | 2 | 0 | 0.5K | 1.3 | `gh pr list` sorts by created, not merged; had to read mergedAt |
| 5 | merged #2694 #2653 #2636 #2630 #2609 #2577, plus open/closed | yes | 2 (`gh api commits?path=` then `gh pr list --json files`) | 0 (first was partial: master only) | 1.8K | 9.6 | no `gh pr list --file`; jq over files of 40 PRs (7 s) |
| 6 | v15.1.0, 2026-11-07, full notes | yes | 1 | 0 | 1.0K | 0.4 | already one |
| 7 | #2613 + 3 comments | yes | 3 | 1 (`--comments` dropped the body) | 5.3K | 2.8 | `gh issue view --comments` that keeps the body; no sort by closed date |
| 8 | #2683 #2603 #2583 #2549 #2346 + PR #2693 | yes | 1 (`gh search issues --no-assignee --include-prs`) | 0 | 0.5K | 1.9 | already one |
| 9 | master, "node.js command-line interfaces made easy" | yes | 1 | 0 | 0.2K | 0.7 | already one |
| 10 | #2651 fixed by #2653 | yes | 2 (`issue list --label bug`, `gh api .../timeline`) | 0 | 1.6K | 2.3 | closedByPullRequestsReferences is empty (fix merged to develop); timeline needs `gh api` |
| 11 | 12 milestones, all closed, nothing open | yes | 1 (`gh api .../milestones?state=all`) | 0 | 0.3K | 0.7 | gh has no milestone command |
| 12 | develop: #2701 #2700 #2682 #2677 | yes | 3 (search commits, branches, commits?sha=develop) | 0 (search commits: default branch only, 1 commit) | 0.6K | 2.5 | `--branch` on search commits |
| 13 | 204 issues+PRs (143+61), 13 commits | partial (GitHub has 220: 16 dropped) | 3 | 1 ("help subcommand" in one arg = exact phrase: 7 rows) | 0.1K | 10.3 | one search over issues, PRs and commits |
| 14 | 2: #2340, #2424 | yes | 2 | 1 (`--reason` flag does not exist) | 2 | 1.4 | a `--reason` flag |

## Findings
- gh is small by default: table output is one line per item, ~100 bytes. Big outputs come only from `issue view`
  bodies and `--json files`.
- Traps hit: a quoted multi-word query becomes an exact phrase (Q13: 7 vs 204); `--comments` hides the body (Q7);
  no `--reason`, no milestone command, no PR-by-file filter, commit search sees the default branch only; `gh search
  issues` returned 204 of 220 search hits (cause unknown, inferred from paging).
- 4 of 14 questions needed `gh api` (REST) or GraphQL: Q5, Q10, Q11, Q12.
