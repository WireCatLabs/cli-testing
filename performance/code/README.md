# Code

Measurements of cli-core's `code_*` domain (pull requests, commits, reviews and releases from GitHub and other code
hosts) and of gthb, the WireCat CLI for GitHub that fills it.

- [schema-sqlite](schema-sqlite/README.md): the proposed `code_*` tables on a synthetic store of 290,000 commits.
  Every Q1–Q19 plan searches an index and runs under 45 ms warm, though three plans read nearly a whole table. The
  doc's routes trace 0.1% of rebased commits to their PR (a first-parent walk: 99.9% in the monorepo) and find 35% of
  a release's PRs; filling generations newest first rewrites 90% of a large repository (2026-12-01).
- [gthb-agent-questions](gthb-agent-questions/README.md): **design, not run.** An agent with gthb against an agent
  with `gh` and one with GitHub's MCP server, on the plan's questions over two public repositories, with a clone
  and an export as the ceiling. Runs after gthb slice 3 (2026-12-01).
- [gthb-usability](gthb-usability/README.md): a usability pilot before the first release. A fresh agent used gthb on
  tj/commander.js like a new user; gh, GitHub's MCP server and github-to-sqlite answered the same 14 questions. gthb
  got 12 right with the best shaped store answers, but 7 questions had to leave the store and the first code sync did
  not finish; 9 issues filed (2026-12-03).
