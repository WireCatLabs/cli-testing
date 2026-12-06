# gthb's summary commands against `gh`: calls and time on four questions

Run 2026-12-06 on gthb built from github-cli branch `feat/summaries-graphql` before release
([github-cli#52](https://github.com/WireCatLabs/github-cli/pull/52), for
[github-cli#32](https://github.com/WireCatLabs/github-cli/issues/32)). Later review fixes on that branch changed what
some answers count in edge cases (merges into another base, force pushes with no shared commit, closed pull requests
waiting for review), not the requests or the answers measured here.

## Why it was run

[Round 2](../gthb-usability/round-2.md) of the gthb usability pilot found that gthb 0.1.0 answered the hard questions
right, but in far more calls than `gh`: 10 calls where `gh` needed 1 for stale branches, 62 where `gh` needed 6 for
repository numbers. An agent pays for every call in time and tokens. The owner chose to add four summary commands
and a read-only `api graphql`, each meant to answer one common question in one command.

The question: does each summary answer the same question as `gh`, in fewer calls, and not slower?

The decision it feeds: whether the summaries ship as they are (github-cli#32), and what to fix next.

## Setup

- **Tools.** gthb run as `node dist/bin/gthb.js` from the branch build. [gh](https://cli.github.com/) 2.96.0.
- **Sign-ins.** gthb on the owner's profile, a fine-grained read-only token. gh on its own sign-in, a classic token.
- **Repositories.** [tj/commander.js](https://github.com/tj/commander.js) (public) and the owner's own small
  repository [leemour/brazecli](https://github.com/leemour/brazecli). On the owner's repository and account this
  page gives totals only.
- **Machine.** Linux, 59 GB RAM, Node 24, Madrid residential connection. Other sessions shared the machine and the
  GitHub rate limit.
- **Method.** [scripts/measure.py](scripts/measure.py) runs each question with gthb (one command) and with gh (the
  fewest gh commands that answer it, as round 2 used them), three rounds in a row. A call is one command an agent
  runs; a request is one HTTP request to GitHub. gthb's requests are counted by
  [count-fetch.mjs](../gthb-usability/scripts/graphql-sync/count-fetch.mjs); each gh command is one request. Seconds
  are wall time per command, summed over a question's calls, median of the three rounds.

  ```sh
  GTHB_JS=/path/to/github-cli/dist/bin/gthb.js GTHB_PROFILE=<profile> python3 scripts/measure.py
  ```

- **Data.** [data/runs.csv](data/runs.csv) (one row per command and round; commands on the owner's data are
  replaced by `(owner data)`), [data/console.txt](data/console.txt) (the totals each tool found), and the answers on
  commander.js in [data/answers/](data/answers/).

## The questions

| Question | gthb | gh |
| --- | --- | --- |
| Q1: which branches have had no commit since 2026-06-08 (commander.js) | `repos branches tj/commander.js --before-time 2026-06-08` | one `api graphql` query of refs with `compare` and merged pull requests, written by hand |
| Q1b: which branches hold work that never reached the default branch (owner's repository) | `repos branches <repo> --unmerged` | list the branches, compare each with the default branch, list the merged pull requests of each branch that is ahead |
| Q2: which force pushes happened since 2026-06-01, and how many commits did each drop (owner's repository) | `repos force-pushes <repo> --since 2026-06-01` | the repository activity list, then one compare per push |
| Q3: repository numbers since 2026-06-01 (commander.js) | `repos stats tj/commander.js --since 2026-06-01` | open pull requests, merged pull requests with reviews (GraphQL search, paged), closed issues, Actions runs, releases |
| Q4: what did one person do in their own repositories since 2026-11-22 (owner's account) | `people activity <login> --since 2026-11-22` | four issue searches (opened, merged, reviewed, issues) and one commit search, each scoped `user:<login>` |

## Results

| Question | gthb calls | gthb requests | gthb s | gh calls | gh s | Same answer |
| --- | --- | --- | --- | --- | --- | --- |
| Q1 stale branches | 1 | 1 | 2.52 | 1 | 0.95 | yes: 5 branches |
| Q1b unmerged branches | 1 | 1 | 1.89 | 4 | 2.39 | yes: none unmerged |
| Q2 force pushes | 1 | 2 | 3.15 | 8 | 5.93 | yes: 7 pushes, 41 commits dropped |
| Q3 repository numbers | 1 | 2 | 5.24 | 6 | 5.39 | yes on the shared numbers: 57 merged, median time to merge 11.1 h, 11 issues closed |
| Q4 one person's activity | 1 | 1 | 3.53 | 5 | 4.43 | yes on pull requests and issues; commits differ, see below |

Round 2 for comparison: gthb 0.1.0 needed 10 calls for Q1 (11.1 s) and 62 calls for Q3 (60.3 s).

One more measurement isolates the cost of one call. The same one-request GraphQL query (`query { viewer { login } }`),
5 runs each with `hyperfine`: gthb 1.85 s mean (1.40 to 2.79 s, 1.13 s of CPU time), gh 0.48 s mean.

## What it showed

1. **One command per question, as intended.** Every question took one gthb command and one or two requests. `gh`
   took 1 to 8 commands. Where `gh` needs one command per branch or per push (Q1b, Q2), gthb's count stays flat as
   the repository grows; `gh`'s grows with it.
2. **gthb is not slower on the questions that need several calls, and is slower on the one that needs one.** Q2 took
   3.2 s against 5.9 s, Q4 3.5 s against 4.4 s, Q3 about the same. On Q1, where a hand-written `gh api graphql`
   query also takes one call, gthb took 2.5 s against 1.0 s.
3. **gthb's own start costs about 1.4 s a call.** The same one-request query takes 1.85 s in gthb and 0.48 s in gh,
   and gthb spends 1.1 s of that on the CPU before and after the request. That fixed cost is what makes Q1 slower.
   It is the next thing to fix for agents, which run many short commands. Round 2 measured 494 ms for `--help` alone.
4. **"Commits" means two different things.** gthb counts GitHub's contributions (commits on default branches,
   GitHub's own definition for a profile); gh's commit search counts every commit with that author in the
   repositories, any branch. On the owner's account the two differ by a factor of about 6. gthb's answer says which
   count it is, and its design document states it; an agent that wants every branch's commits must ask
   `api graphql` or the commit search.
5. **Definitions in Q3 differ from round 2's script.** gthb measures time to first review over pull requests opened in
   the window (56), round 2 over merged pull requests; gthb's checks are the combined status of each default-branch
   commit (1 failed of 49), round 2 counted Actions runs; gthb's 90th percentile is the nearest rank (234.7 h to
   merge), round 2 interpolated (222.6 h). The median time to merge, the merged and closed counts agree exactly.

## What was not measured

- Agents choosing the commands. Here a script ran the right command for each tool. Whether an agent finds the
  summary from the skill and `--help` is a separate test.
- Tokens. The answers' sizes are in `runs.csv` (`bytes`), but no agent read them.
- Large repositories. commander.js has 9 branches and 57 merged pull requests in the window; the page caps (10 pages
  of 100) were not reached.
- GitHub's MCP server. Round 2 showed its default toolsets have no compare, activity or Actions tools for these
  questions.
- The cold start of gthb (first run after install) and a machine without other load.
