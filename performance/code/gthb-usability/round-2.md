# gthb 0.1.0 after release: real tasks, search and speed against `gh` and GitHub's MCP server (round 2)

**Status: a scripted comparison, run 2026-12-05 on gthb 0.1.0, one run of each command.** Not a
[benchmark round](../../../docs/dev/BENCHMARK-RUNBOOK.md): no agent answered the questions, nothing was scored blind,
and no independent review checked the setup. A person-written script ran the same task with each tool and checked the
answer against a ground truth taken from GitHub. Round 1, the usability pilot before the release, is in
[README.md](README.md).

## Why it was run

gthb 0.1.0 reached npm on 2026-12-04. The owner asked for a thorough check of the released version on the tasks a
developer brings to a GitHub tool, not on the 14 simple questions of round 1:

- what a person did over two weeks, and who is active in a repository;
- lost work: branches with commits that never reached the default branch, closed pull requests, commits overwritten by
  a force push;
- repository health numbers: time to review and to merge, review load, CI failures, release gaps;
- search with the words a user really types, typos included;
- speed: start time, memory, the size of what an agent must read before the first call.

The question: where does gthb answer as well as `gh` and GitHub's MCP server, and where does it cost more calls, time
or bytes? The decision it fed: which gthb features and fixes come next. They are filed in
[WireCatLabs/github-cli](https://github.com/WireCatLabs/github-cli/issues), first as
[#32](https://github.com/WireCatLabs/github-cli/issues/32) (summary commands, read-only GraphQL, semantic search by
default).

## Setup

- **Tools.** gthb 0.1.0, built from commit `36a8bf6` (the commit npm lists as the 0.1.0 package's `gitHead`), run as
  `node dist/bin/gthb.js` with every folder moved and no keyring (`DBUS_SESSION_BUS_ADDRESS=disabled:`).
  [gh](https://cli.github.com/) 2.96.0. [github-mcp-server](https://github.com/github/github-mcp-server) 2.3.0 in local
  docker (`ghcr.io/github/github-mcp-server`, stdio, `GITHUB_READ_ONLY=1`, default toolsets).
- **Tokens.** gthb refuses classic tokens, so it ran on a fine-grained, read-only test token scoped to
  `leemour/brazecli`. gh and the MCP server ran on a classic token, which sees more. An organization whose policy
  refused the fine-grained token was left out.
- **Repositories graded.** Only what gthb's token can read, so every tool is graded on the same data:
  [leemour/brazecli](https://github.com/leemour/brazecli) (the owner's own, small) and
  [tj/commander.js](https://github.com/tj/commander.js) (public, 1,173 issues, 5,007 comments, many contributors).
  The user-activity task (S1a) also counts public activity across GitHub.
- **Ground truth** came from `gh api` (REST and GraphQL) on the classic token before grading, with one exception: the
  force-push answer (S2c) was corrected after grading had started, when the repository activity API turned up force
  pushes that the events API does not show. Every tool was re-graded against the corrected answer.
- **Machine.** Linux, 59 GB RAM, Node 24, Madrid residential connection. Other sessions shared the GitHub rate limit.
- **Scripts** are in [scripts/round-2/](scripts/round-2/). Set `UX_WORK` to a work folder and `GTHB_JS` to
  github-cli's `dist/bin/gthb.js`:

  ```sh
  node scripts/round-2/signin.mjs me leemour keyring      # gthb profile in $UX_WORK/w, token on stdin only
  node scripts/round-2/signin.mjs tj tj keyring           # a second profile: one owner per profile
  scripts/round-2/g.sh S2a gthb me api repos list-branches --owner leemour --repo brazecli --json=name
  scripts/round-2/g.sh S2a gh api repos/leemour/brazecli/branches -q '.[].name'
  node scripts/round-2/mcp.mjs run scripts/round-2/mcp-calls.json   # every github-mcp call of the round
  python3 scripts/round-2/truth_s3.py                     # S3 with gh (GraphQL); also the S3 ground truth
  python3 scripts/round-2/s3_gthb.py                      # S3 with gthb's api group only
  python3 scripts/round-2/s4.py gh                        # S4; also gthb-api, gthb-api-semantic, gthb-local
  ```

  `g.sh` writes one row per command to `cmd.csv` (tag, tool, exit, seconds, bytes). Startup timings used
  `hyperfine --runs 15` (warm) and `--runs 10` (cold) on `perf-g.sh` and `perf-gcold.sh`, which gives every run a
  fresh Node compile cache. Peak memory is `/usr/bin/time -f %M`. MCP tool lists came from `mcp-probe.mjs`.
- **Data.** [data/round-2/](data/round-2/): `log.csv` (one row per scenario and tool), `cmd.csv` (every gh and gthb
  command), `mcp-log.csv` (every MCP call), `s4-*.csv` (search, per query), `s3-gh.json` and `s3-gthb.json` (the S3
  numbers each tool produced). Rows that touched the refused organization were removed.

## Results

### Real tasks: time to a correct answer

Seconds are the sum over the calls of one scenario. "Not run" means the round did not try it; the reason follows.

| Scenario | gthb | gh | GitHub MCP |
| --- | --- | --- | --- |
| S1a: what did leemour do in the last 2 weeks (counts) | right for its token, 6 calls, 8.0 s | right, 6 calls, 29.1 s (6.1 s without a capped first try) | right, 5 calls, 3.6 s |
| S1b: who is most active in commander.js, 30 days | right, 2 calls, 2.7 s | right, 2 calls, 1.2 s | not run |
| S2a: a branch with unmerged commits (brazecli) | right, 3 calls, 4.1 s | right, 3 calls, 1.5 s | partial, 2 calls, 0.7 s: no compare tool in the default toolsets |
| S2b: closed unmerged PRs that had an approval (commander) | right, 3 calls, 4.2 s | right, 2 calls, 1.7 s | right, 1 call, 0.9 s |
| S2c: commits lost to a force push (brazecli) | right, 2 calls, 2.3 s, through an endpoint its docs do not point to | right, 2 calls, 1.1 s | no answer: no events or activity tool in the default toolsets |
| S2d: where did my PR about contract tests go (brazecli) | right, 2 calls, 2.4 s | right, 1 call, 0.8 s | right, 1 call, 0.6 s |
| S2e: branches with no commit for 180 days (commander) | right, 10 calls, 11.1 s | right, 1 call, 0.6 s | not run: `list_branches` has no dates, so one more call per branch, as gthb |
| S3: repository health numbers (commander, since 2026-06-01) | right, 62 calls, 60.3 s, 27 KB | right, 6 calls, 5.3 s, 0.8 KB | not run: the default toolsets have no Actions, and reviews come one PR at a time |

All 8 scenarios that gthb ran came out right. The answers that mattered:

- **S1a.** Over GitHub as a whole, gh counts 2,490 PRs opened, 2,446 merged, 47 reviewed, 87 issues opened and 3,326
  commits; public only: 2,117, 2,091, 10, 87 and 2,140. gthb returned exactly the public column, because the
  fine-grained token cannot see the private repositories, and still marked the answer `complete: true`. gh and the MCP
  server, on the classic token, returned the full numbers. gh's first try, `gh search prs --limit 1000`, took 23 s and
  stopped at 1,000 of 2,490 without a warning.
- **S2a.** `fix/utc-time` in brazecli is 2 ahead and 2 behind `main`, but its 2 commits arrived through the
  squash-merged PR #48. The right answer is "stale, already merged, safe to delete". A bare ahead count says "2
  unmerged commits".
- **S2c.** The events API holds no push in brazecli, so the first answer of every tool was "none", and it was wrong.
  The repository activity API (`GET /repos/{owner}/{repo}/activity?activity_type=force_push`) lists 7 force pushes in
  brazecli; one of them dropped 8 commits that are still reachable by sha. gthb has the endpoint
  (`api repos list-activities --activity-type force_push`) and it works with the fine-grained token, but neither the
  skill nor `--help` leads to it for lost commits. gthb's events answer also drops `payload`, so `before` and `head`
  are gone even where a push event exists.
- **S3.** Both tools produced the same numbers: 57 PRs merged since 2026-06-01, time to merge median 11.1 h (p90
  222.6 h), time to the first review by someone else median 3.8 h (p90 123.0 h), 11 issues closed (median 34 days),
  31 CI runs on `master` with 0 failures, releases on 01-31, 02-21, 05-29 and 11-07. gh did it with one GraphQL search
  that carries reviews. gthb has no GraphQL, so it fetched reviews one PR at a time.

### Search: 10 queries a user would type, target issue in the top 5 (commander.js)

| # | Query | Target | gh | gthb api | gthb api, semantic | GitHub MCP | gthb local |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | varadic opton weird behaviour | #2645 | miss | miss | 1 | 1 | miss |
| 2 | --no prefix flag parsed wrong | #2413, #1806, #1918 | miss | miss | 2 | 2 | refused |
| 3 | pass my own enviroment object not process.env | #2549 | miss | miss | 1 | 1 | miss |
| 4 | async exit override | #2446 | miss | miss | 1 | 1 | 1 |
| 5 | electron argv wrong | #2603 | 1 | 1 | 1 | 1 | 1 |
| 6 | description wrapped when stdout columns undefined | #2508 | 1 | 1 | 1 | 1 | 1 |
| 7 | unicod placholder variadic | #2614 | miss | miss | 2 | 2 | miss |
| 8 | plugin api rfc | #2505 | 1 | 1 | 1 | 1 | 1 |
| 9 | вариативная опция странное поведение (query 1 in Russian) | #2645 | miss | miss | miss | miss | miss |
| 10 | autocomplete for bash zsh | #2008 | miss | miss | miss | miss | miss |
| | **In the top 5** | | **3** | **3** | **8** | **8** | **4** |
| | Seconds for all 10 | | 15.3 | 15.0 | 20.2 | 9.5 | 5.6 |

A number is the target's rank; "miss" means the search ran and the target was not in the top 5.

- gh is `gh search issues -- <words>` (lexical). gthb api is `api search issues-and-pull-requests` with its default,
  lexical search. "gthb api, semantic" adds `--search-type semantic`. The MCP server's `search_issues` sends
  `search_type=semantic` on its own. gthb local is `issues search` over gthb's own copy, words only, because no
  embedding model was installed.
- gthb's semantic run is the second pass. The first pass hit HTTP 403 on 4 of 10 queries: GitHub allows about 10
  semantic searches a minute, and gthb's error gave no time to retry. The second pass waited 7 s before each query;
  the per-query seconds in `s4-gthb-api-semantic.csv` include that wait, the 20.2 s total does not.
- gh's first run passed the query as one quoted argument, which GitHub reads as a phrase, and scored 0 of 10. The
  table shows the second run, with the words passed apart.
- gthb local needs every word to match and has no typo tolerance. It read `--no prefix…` as an unknown option `--no`.
  Its copy took a sync of 1,173 issues and 5,007 comments; each query then took 0.55 s.

### Speed and size

| Measure | gthb | gh | Other |
| --- | --- | --- | --- |
| `--help`, warm Node compile cache (mean of 15) | 494 ms | 27 ms (`gh help`) | `node -e 0` 22 ms; linear-cli, another WireCat CLI on the same base, 463 ms |
| `--help`, cold compile cache (mean of 10) | 938 ms | | |
| `--version` warm / cold | 51 / 67 ms | 39 ms | |
| `doctor` warm / cold | 499 / 859 ms | | |
| `commands --json` warm / cold | 726 / 1,109 ms, 830 KB of output | | |
| `api pulls list --help` | 451 ms | 28 ms (`gh issue list --help`) | |
| Peak memory of `--help` (RSS) | 198 MB | 37 MB | |
| Package on npm, unpacked | 20.1 MB | | |
| MCP `tools/list` | 3 tools, 3.6 KB | | github-mcp default toolsets: 27 tools, 71 KB; all toolsets: 57 tools, 153 KB |

- gthb's MCP server lists three tools: one finds a command, one runs a read, one runs a write. The list is small, but
  each new kind of task costs the agent one search call first. github-mcp sends every tool up front.
- One GraphQL query through `gh api graphql` fetched 49 brazecli PRs with their reviews and comments in 1 request,
  4.1 s and 29 rate-limit points. The same over REST is about 5 requests per PR, about 245.
- gthb's first sync of commander.js ran 8.4 minutes (after a 2.3-minute wait for a shared lock on the machine). Issues
  and comments finished; the code stage stopped at its request budget of 378 requests, with 1,570 PR details left.

## What it showed

1. **gthb gets the hard answers right, but slower and in more calls.** On 5 of the 8 scenarios, gthb took 2 to 3
   times as long as gh; Node start (about 0.5 s per call) is likely most of it. Where gh uses one GraphQL query
   (stale branches, repository numbers), gthb needed 10 and 62 calls, 11 and 60 s. A read-only GraphQL command or
   summary commands close that gap.
2. **Lost work needs an endpoint nobody finds.** Force pushes are visible only through the repository activity API.
   gthb has it, gh reaches it through `gh api`, the MCP server has no tool for it. Every tool's first answer, from
   events, was wrong.
3. **A narrow token gives a quiet partial answer.** gthb counted only public activity in S1a and still said
   `complete: true`. A note on what the token cannot see would make the gap visible.
4. **Search is good only in semantic mode, and gthb does not turn it on.** Semantic search found 8 of 10 targets
   against 3 of 10 for lexical, in gthb and in gh alike. GitHub's MCP server uses semantic search by default; gthb
   needs `--search-type semantic` and then meets a rate limit without a retry time. No tool found the Russian query
   or the autocomplete issue.
5. **Start cost and size.** gthb starts in about 0.5 s against gh's 27 ms (linear-cli, on the same base, 463 ms) and
   takes 198 MB against 37 MB. Its MCP tool list is 20 times smaller than github-mcp's default, but `commands --json` is
   830 KB, too big to hand to an agent whole.
6. **One owner per profile also applies to public repositories.** Reading tj/commander.js needed a second profile
   with the same token; `repos add` under the first one was refused.

## What was not measured

- Russian or other non-English text inside issues: query 9 asked in Russian about English issues, nothing more.
- gthb's local search with an embedding model: none was installed, so `issues search` matched words only.
- Repeat runs: every number is one run, and the network and a shared rate limit add noise to every second.
- Private repositories, and organizations: the graded data is one small personal repository and one busy public one.
- An agent choosing its own commands, and its turns and tokens end to end. Round 1 had agents; this round ran scripts.
- github-mcp with extra toolsets (Actions, events), which would answer S2c, S2e and S3 at a cost in tool-list size.
