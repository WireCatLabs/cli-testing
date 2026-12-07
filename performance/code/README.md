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
  [Round 2](gthb-usability/round-2.md) on the released 0.1.0: all 8 harder tasks (user activity, lost branches and
  force-pushed commits, repository health numbers) right, but 2 to 3 times slower than gh on most, and 10 and 62 calls
  where gh's GraphQL needed 1 and 6; semantic search found 8 of 10 fuzzy queries against 3 for lexical, and gthb does
  not use it by default; `--help` 494 ms and 198 MB against gh's 27 ms and 37 MB (2026-12-05).
  [First code sync over GraphQL](gthb-usability/graphql-sync.md): 25 pull requests with their parts a request
  instead of 5 REST requests each; brazecli 275 s to 32 s, commander.js complete in one run (2026-12-05).
  [Summary commands](gthb-summaries/README.md): stale and unmerged branches, force pushes, repository numbers and one
  person's activity in one gthb command and 1 to 2 requests each, where gh took 1 to 8 commands, with the same
  answers; gthb faster on the multi-call questions (force pushes 3.2 s against 5.9 s) and slower on a single call,
  because its own start costs about 1.4 s (2026-12-06).
  [Sync with nothing new](gthb-usability/unchanged-sync.md): one read of the repository record a run, ETags on lists
  and a one-item probe before the pull request page; two repositories on the fake from 25 counted requests to 1
  (2026-12-05).
- [gthb-startup](gthb-startup/README.md): where gthb's start goes (714 ms of `--help`: about 330 ms is loading
  cli-core's one 9.9 MB chunk, 110 ms building every command) and the first cuts: github-cli#57 cuts the package from
  20.3 to 9.0 MB unpacked; skipping the `api` group's 598 commands saved `status` 0.14 s of CPU but broke `api.*`
  permission keys, so it waits for cli-core (2026-12-06). After cli-core 3.15.6 and cli-base 3.2.11, an `api` operation
  uses 0.25 to 0.32 s less CPU and 75 MB less memory; the two live commands use 0.06 to 0.09 s more (2026-12-06), a
  second full garbage collection. With the `api` group built only when named (cli-core#3815), gthb's own commands
  use 0.15 to 0.19 s less CPU and 20 MB less memory, and the live commands' extra CPU is gone (2026-12-07).
