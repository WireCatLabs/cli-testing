# gthb as a new user meets it, against `gh`, GitHub's MCP server and github-to-sqlite

**Status: a usability pilot, run 2026-12-03 on gthb 0.1.0 before its first npm release.** Not the benchmark round in
[gthb-agent-questions](../gthb-agent-questions/README.md): one agent per tool, no blind scoring, one repository. It
answers "what does a user trip over", not "which tool wins".

**Round 2 (2026-12-05), on the released gthb 0.1.0:** harder tasks (user activity, lost work, repository health
numbers), search with typos and speed, against `gh` and GitHub's MCP server: [round-2.md](round-2.md).

**First code sync, REST against GraphQL (2026-12-05):** brazecli's first sync from 275 s and 279 requests to 32 s
and 35; commander.js finishes in one run (all 1,504 pull requests) where 0.1.1 read 68:
[graphql-sync.md](graphql-sync.md).

**Sync with nothing new (2026-12-05):** two repositories on the fake from 25 counted requests to 1, 25 of 26 answered
with a free 304: [unchanged-sync.md](unchanged-sync.md).

## Why it was run

gthb was about to be published. The owner asked to use it the way a normal user or agent would, next to the tools
people use for GitHub today, and to record every friction: extra calls, data not found, commands that do not exist,
bad answer shapes, too many tokens, slow steps. The findings decide what changes before or right after the first
release; each became an issue in [WireCatLabs/github-cli](https://github.com/WireCatLabs/github-cli/issues).

## Setup

- **Repository:** [tj/commander.js](https://github.com/tj/commander.js), public: 1,173 issues, 5,006 issue comments,
  about 1,607 pull requests. Read only everywhere.
- **Questions:** 14, written once and asked the same way to every tool ([TASKS.md](TASKS.md)). Ground truth from
  GitHub's REST and GraphQL API, written before grading ([truth.md](truth.md)).
- **Agents:** Claude Opus 5.5 subagents. The gthb agent had only what a user has: `--help`, the skill, the README and
  error messages, not the source code. A second agent ran the three other tools.
- **Tools:** gthb at commit `97f5207` (main, 0.1.0 unreleased) with a fine-grained read-only test token;
  [gh](https://cli.github.com/) 2.96.0; [github-mcp-server](https://github.com/github/github-mcp-server) from
  `ghcr.io/github/github-mcp-server` (stdio, `GITHUB_READ_ONLY=1`); [github-to-sqlite](https://github.com/dogsheep/github-to-sqlite)
  through `uvx`.
- **Machine:** Linux, 59 GB RAM, Madrid residential connection; other sessions shared the GitHub rate limit, so
  request counts are approximate.
- **Scripts:** [scripts/](scripts/) (`g.sh` wraps one gthb call and logs exit, time and bytes; `mcp.mjs` speaks MCP
  JSON-RPC to the server's container; `gts.mjs` runs github-to-sqlite; `signin.mjs` signs gthb in with the token on
  stdin and file credential storage). Each per-command row is in [data/](data/) (`<tool>-log.csv`), each answer in
  `<tool>-answers.md`.

## Results

**Correct answers out of 14** (partial counts as not correct):

| Tool | Correct | Partial | Wrong or missing | Setup before the first answer |
| --- | --- | --- | --- | --- |
| gthb | 12 | 1 (Q13) | 0 (Q2 plausible) | sign-in, `repos add`, `sync`: issues in ~4 min, code stage not finished after ~700 requests |
| gh | 13 | 1 (Q13) | 0 | none (already signed in) |
| github-mcp | 11 | 2 (Q5, Q13) | 1 (Q11, no milestone tool) | 3.5 s image pull; 71 KB tool list (~18K tokens) sent to the agent every session |
| github-to-sqlite | 11 | 2 (Q5, Q13) | 1 (Q12, default branch only) | 5.6 min and ~450 requests for the whole repository |

**Per answer:** local gthb reads took 0.6–0.9 s (Node start included), gthb `api` calls 2–3 s, gh 0.4–3.6 s (10 s
for a search over 220 results), github-mcp 0.6–4.6 s, github-to-sqlite queries 0.01–0.07 s. Typical answer sizes: gh
0.1–2.7 KB, github-to-sqlite under 5 KB, github-mcp 0.5–13 KB (34 KB for Q13), gthb 0.1–7 KB for store reads but
4–300 KB when it went to the `api` group without a field list.

## What it showed

1. **gthb's store reads are the best shaped answers of the four** when the data is in the store: `issues list
   --compact` is one line per issue (96 bytes for 6 issues), `repos show` answers Q9 in 0.5 KB.
2. **But 7 of 14 questions had to leave the store.** Sync copies pull requests, reviews, commits and releases, yet no
   command reads them back, so the agent fell to the live `api` group, which is slower and 10–100 times larger than
   gh's table output by default. ([#17](https://github.com/WireCatLabs/github-cli/issues/17),
   [#21](https://github.com/WireCatLabs/github-cli/issues/21))
3. **The first sync of a busy repository does not finish in a session.** About 5 requests per pull request at 60 a
   minute leaves ~2 hours for commander.js, and plain `sync` prints nothing while it runs. github-to-sqlite copies the
   same repository, without reviews and changed files, in 5.6 minutes.
   ([#18](https://github.com/WireCatLabs/github-cli/issues/18))
4. **Names cost attempts.** The first screen showed `api repos-pulls-list`, which does not exist (fixed in the same
   day's PR, with a test that every first-screen command exists). Issue filters use tracker words (`state:unstarted`,
   `team:`, `sprint:`) where users type `is:open`, `repo:`, `milestone:`, and there is no date filter.
   ([#20](https://github.com/WireCatLabs/github-cli/issues/20))
5. **Data silently missing:** the timeline answer lost the `cross-referenced` events that link an issue to the PR
   that fixed it ([#19](https://github.com/WireCatLabs/github-cli/issues/19)); search's own "next page" command
   returns nothing ([#23](https://github.com/WireCatLabs/github-cli/issues/23)); short refs like `#806` are refused
   with "run sync" ([#22](https://github.com/WireCatLabs/github-cli/issues/22)).
6. **The rivals have the same blind spots elsewhere.** gh has no milestone command and no filter by changed file,
   and turns two quoted words into a phrase search (7 hits instead of 204). github-mcp sends ~18K tokens of tool list
   per session, has no milestone or timeline tool, and returns full JSON unless the agent passes `fields`.
   github-to-sqlite knows only the default branch and has no reviews.

## What was not measured

- Agent turns and tokens end to end: answers were logged per command, not per conversation.
- A second repository, a private repository, or an organisation with many repositories.
- gthb's MCP server and `wcat search all` as an agent's first step (`wcat` was not installed for the run).
- Repeat runs: every number is one run.
