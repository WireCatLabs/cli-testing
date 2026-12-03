# github-mcp (github/github-mcp-server, docker image latest, read-only) answers, 2026-12-03

Run for real: `mcp.mjs` spawns `docker run -i --rm -e GITHUB_PERSONAL_ACCESS_TOKEN -e GITHUB_READ_ONLY=1
ghcr.io/github/github-mcp-server stdio` with the token from `gh auth token` in process memory (never printed or
written). Log: `github-mcp-log.csv` (CORRECTION rows fix the auto `ok`). Tool outputs: `out-github-mcp/`.

Setup: `docker pull` 3.5 s (51 MB image); server start 0.3-1.1 s per session; no extra sign-in beyond a token.
Fixed context cost: `tools/list` = 27 tools, **71,009 bytes (~18K tokens)** with default toolsets; 57 tools,
**153,159 bytes (~38K tokens)** with `GITHUB_TOOLSETS=all`. That is paid once per agent session before any question.

| Q | Answer | Correct | Calls | Failed | Bytes | Sec | Notes |
|---|---|---|---|---|---|---|---|
| 1 | #2603; all 6 open listed | yes | 1-2 | 0 | 3.8K without `fields` (one issue with full body), 1.1K with | 0.9 | `fields` projection is the size lever |
| 2 | #806, #505, #1898, #1128 ... | yes | 1 | 0 | 1.1K | 1.8 | `search_issues` is semantic; found #505 that keyword search ranked low |
| 3 | issues #2645 #2613 #2690; 20 PRs by updated | yes | 2 | 0 | 4.3K | 2.1 | no date filter for PRs: agent must cut the list itself |
| 4 | #2701, abetomo APPROVED "👍" | yes | 2 (+1 list from Q3) | 0 | 0.6K (+3.6K) | 1.3 | reviews with user avatar URLs |
| 5 | #2653 #2636 #2630 #2544 ... | partial | 2 | 0 | 13.3K (8.7K without fields for 10 commits) | 1.5 | commit history per branch only; misses #2694 #2609 #2577 |
| 6 | v15.1.0 + notes | yes | 1 | 0 | 2.7K | 0.7 | |
| 7 | #2613 body + 3 comments | yes | 3 | 0 | 7.2K | 1.9 | no `closed_at` field in `list_issues`; updated as proxy |
| 8 | 5 issues + PR #2693 | yes | 2 | 0 | 1.0K | 1.1 | |
| 9 | master + description | yes | 1 | 0 | 0.5K | 0.6 | no repo-info tool; `search_repositories "repo:"` works |
| 10 | #2651 -> #2653 (merged, develop) | yes | 4 | 0 | 4.6K | 2.6 | no timeline tool; found via `search_pull_requests "2651"` then `pull_request_read` |
| 11 | cannot list milestones | no | 1 | 1 | 0.6K | 1.3 | no milestone tool even with all toolsets |
| 12 | develop #2701 #2700 #2682 #2677 + release/16.x merges | yes | 4 | 0 | 3.7K | 2.0 | branch walk needed, like gh |
| 13 | 88 issues (semantic), 63 PRs, 13 commits | partial | 3 | 0 | 34.3K | 4.6 | `search_commits` has no `fields`: 22.7K for 13 commits |
| 14 | 2: #2424, #2340 | yes | 1 | 0 | 0.3K | 1.3 | search qualifiers work inside the semantic tool |

## Findings
- Size: JSON with full bodies, user objects and avatar URLs unless the agent passes `fields`. With `fields` it is
  close to gh's `--json`; without it, 3-8x larger. `search_commits` and `pull_request_read get` have no projection.
- The 71K-byte tool list is the largest single cost: more than all 14 answers together with `fields`.
- Gaps: milestones, timeline/linked PRs, PR-by-file, repo info (workaround), date filters on PRs.
