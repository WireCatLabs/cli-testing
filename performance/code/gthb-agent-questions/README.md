# gthb against `gh` and GitHub's MCP server: the design

**Status: design, not run. It runs after gthb slice 3 (commits) ships.** Nothing below is a result. The round follows
[BENCHMARK-RUNBOOK.md](../../../docs/dev/BENCHMARK-RUNBOOK.md) and [AGENT-TESTS.md](../../../docs/dev/AGENT-TESTS.md):
this design, an independent review, the owner's look, then a 2-question pilot.

Written 2026-12-01 from section 11 of the gthb plan (`plans/2026-12-01-github-cli/plan.md` in the private docs
repository). Two changes from the plan: the plan puts results under `performance/github/`, and this page lives under
`performance/code/` beside the [schema measurement](../schema-sqlite/README.md), because gthb stores code history in
cli-core's provider-neutral `code_*` domain. The plan's ceiling is a clone with `git` and grep; here it also gets an
export, because a clone holds no PRs or reviews.

## Why it will be run

gthb (`@wirecat/github-cli`) keeps a local, linked copy of a repository's pull requests, reviews, comments, commits,
releases and issues. The bet in the plan is that an agent answers code-history questions ("who changed `src/auth/`
in the last 3 months, and why?", "which agent PRs were reverted within a week?") in one or two commands, with no
GitHub calls. Today an agent asks `gh` or GitHub's MCP server one call at a time. GitHub's REST search returns at most
1,000 results per search and allows 30 requests a minute (10 for code search); GraphQL, which `gh` uses for most
commands, has its own limits ([search](https://docs.github.com/en/rest/search/search?apiVersion=2022-11-28#rate-limit),
[GraphQL](https://docs.github.com/en/graphql/overview/rate-limits-and-query-limits-for-the-graphql-api), read
2026-12-01).

The question: on the plan's questions, asked the way a developer asks them, does an agent with gthb answer correctly
more often, with fewer tool calls and less time than an agent with `gh` or with GitHub's MCP server?

The decision it feeds: whether gthb's next work goes to more sources (slice 4 projects, slice 5 cross-source) or back
to the question families where it loses.

## Contestants

Each contestant is pinned on the day of stage 0 and frozen for the whole round
([as it ships](../../../docs/dev/BENCHMARK-RUNBOOK.md#1-before-any-data)). A later release is a new row and an
amendment, never a swap.

| Row | Tools the agent has | How it ships | Ranked |
| --- | --- | --- | --- |
| A. `gh` | `gh`, `git` in the clone | the latest `gh` release on stage 0, with a read-only token. Whether `gh` ships an agent skill or extension is checked in its own docs and releases on the pin day, and used if it does | yes |
| B. GitHub MCP | GitHub's MCP server ([github/github-mcp-server](https://github.com/github/github-mcp-server)), `git` in the clone | the local server, pinned by release and image digest, `--read-only`, default toolsets (`context, repos, issues, pull_requests, users`, per its README on 2026-12-01). The hosted server is left out because it cannot be pinned. Its `list_commits` takes a path, so commit questions are answerable without the `git` toolset, which stays off as shipped | yes |
| C. gthb | `gthb`, `git` in the clone | the release that ships slice 3, its default skill, a synced store ([sync cost](#sync-cost)), `repos add --path` linked to the clone | yes |
| Ceiling | the clone with `git`, `rg`, `jq`, Python, and a full JSON export of the repository's issues, PRs, reviews, comments and releases | not a tool people use | **no** |

Why each:

- `gh` and the MCP server are what a developer's agent uses today for GitHub (plan, section 1). Steampipe reads the
  live API on every query, and github-to-sqlite has no agent interface; the review may add github-to-sqlite with its
  SQLite file as a fourth row.
- **Every row works inside a clone of the repository.** That is the real situation: an agent runs in the user's
  checkout. Q8 and Q9 need `git log -L` and `git blame` in every row. The clone is made on the freeze day, read-only,
  with its `origin` removed so no row can fetch newer data.
- **The ceiling is labelled "ceiling, not a tool people use"**, never ranked, and a gap to it is never called a loss.
  Its export is made once with the REST API on the freeze day.

## Repositories

Public repositories only. No private repository and no data of the owner's. Sizes and merge shapes were read on
2026-12-01 with these commands (public data, any read-only token):

```sh
gh api graphql -f query='query{repository(owner:"cli",name:"cli"){pullRequests{totalCount} issues{totalCount}
  releases{totalCount} defaultBranchRef{target{... on Commit{history{totalCount}}}}}}'
gh api graphql -f query='query{repository(owner:"cli",name:"cli"){pullRequests(last:100,states:MERGED){nodes{
  mergeCommit{parents{totalCount}}}}}}' --jq '[.data.repository.pullRequests.nodes[].mergeCommit.parents.totalCount]'
```

The same with `owner:"WireCatLabs",name:"cli-core"`.

| Repository | Size | Why |
| --- | --- | --- |
| [WireCatLabs/cli-core](https://github.com/WireCatLabs/cli-core) | 3,770 commits on `main`, 3,483 PRs, 59 issues, 26 releases | Many PRs are written by coding agents and carry `Co-Authored-By` trailers, so Q3 and Q10 have real answers. All of the last 100 merged PRs have a one-parent merge commit (squash or rebase; the two cannot be told apart from that). Tickets live elsewhere, so the ticket families test saying "none" |
| [cli/cli](https://github.com/cli/cli) | 12,714 commits on `trunk`, 4,899 PRs, 6,782 issues, 213 releases | `gh` itself: a large, long-lived project with linked issues and many releases. 92 of its last 100 merged PRs have a two-parent merge commit. It is `gh`'s and the MCP server's home ground, so a gthb win here is not one picked for it |

The schema measurement found that a rebased commit is the hard case for Q8 and Q9
([schema-sqlite](../schema-sqlite/README.md#what-it-showed)). Stage 0 measures each repository's merge-method mix
(commits on the main branch per merged PR), and the review decides whether a rebase-merge project joins as a later
stage. `nodejs/node` was considered for that and left out of the first round: a full sync of its PRs is expected
(not measured) to take many hours inside GitHub's 5,000 requests an hour; cli/cli's measured sync gives the estimate.

A WireCat repository could favour gthb if its question writer knew it. Questions are written as below, by agents
that see only the source, and the owner rejects any that use inside knowledge.

## Questions

The plan's Q1–Q19 are question **families**, not the wording. Left out: Q18 (Projects v2 boards; it lands in slice 4)
and Q12 ("open PRs waiting for my review"): the test account has no review requests, and "me" means something
different to each tool.

For each repository, each remaining family gets one question written from a real fact in that repository. A family
with no real fact in a repository (likely: Q2 and Q13 "by ticket" on cli-core, which has 59 issues and its tickets
elsewhere) is dropped for that repository, and the denominators shrink with it. At most 17 × 2 = **34 main
questions**, counted exactly at stage 0.

On top of the main set, scored apart:

- **4 questions with no answer** in the data (2 per repository), so a made-up answer shows as confidently wrong.
- **Variants**: 3 facts (2 on cli/cli, 1 on cli-core) asked in 3 wordings each, 9 questions.

How a question is written ([AGENT-TESTS.md](../../../docs/dev/AGENT-TESTS.md#questions)):

1. Agent 1 picks the source fact (a PR, a commit, a review comment, a release) and writes the key: the answer and
   the GitHub URLs that prove it.
2. Agent 2 sees only the source and style samples of the owner's real prompts, and writes the question the way the
   owner asks: a full sentence, often unsure, often asking for a judgement.
3. Agent 3 adds the errors: a misspelled login, a wrong month, a path half-remembered.
4. The owner rejects any that do not sound like him.

The main set covers on purpose: questions that name no repository, PR number or path; a mangled login or a name close
to another contributor's; words with two meanings in the data ("release" as a GitHub release and as a word in a PR
title); a misremembered detail; tasks that need many PRs or commits (Q7, Q11, Q14); forms (3 keywords, a vague list,
a long dictation without punctuation, a mixed Russian and English sentence), each form on a few questions only.

**The keys are frozen at a cutoff.** Rows A and B read live GitHub, and the repositories keep moving. Every question
is about a fact that holds before the freeze day and names its time window when it is about recent time ("in the
3 months before 1 March"). Keys are checked again on each run day. A key that changed is re-keyed or dropped before
scoring, for every row alike.

## Data checks and gates

Data checks are code, run before every stage ([AGENT-TESTS.md](../../../docs/dev/AGENT-TESTS.md#data)). A failed
check stops the stage, except input parity, whose gaps are recorded as gthb's real coverage:

- Each key's evidence URL resolves and still says what the key says.
- Each answer appears only in its evidence records in the export, so a hit elsewhere cannot score by luck.
- **Size against context**: for each repository, the export in records and in tokens, and a written verdict on
  whether it fits the agent model's context window. cli/cli's issues and PRs alone are over 11,000 records; cli-core's
  3,500 PRs may fit. If an export fits, the ceiling row gets a call budget so it cannot read the archive whole.
- **Input parity**: gthb's store holds every PR, review, comment, commit and release of the export, compared record by
  record by id. The system prompt and tool list each row's agent receives are hashed; the only allowed differences
  are the tool line, row B's MCP tool list and row C's skill
  ([runbook, step 3](../../../docs/dev/BENCHMARK-RUNBOOK.md#3-pilot-then-review-then-scale)).
- **Admission gates by score**: an answer-key agent scores full marks and an agent with no tool scores low, before
  stage 1.
- `df -h /home` before the export and the sync.

## Setup

- **Agent**: Claude Code, one model for every row, `claude -p`, a fresh config folder and home per session. The
  provider and subscription are the owner's choice (see [needs](#needs-from-the-owner-before-stage-0)), recorded on
  every row. The quota and its reset time are checked before each stage.
- **Prompt**: the question plus one line naming the tool and where its instructions are. No search procedure.
- **Same environment**: one `TZ`, the same clone path, the same Claude Code settings. **WebFetch and WebSearch are
  off in every row**, so no row reaches github.com around its tool. A row sees only its own tool: row C has no `gh`,
  no GitHub token and no network at question time; rows A and B have no gthb store. The environment, mounts and
  prompt are diffed per row before stage 1.
- **GitHub sign-in**: a dedicated read-only fine-grained token for public repositories, from a test account. Never
  the owner's account or his own `gh` login. Row C's sync uses the same token.
- **Stores**: gthb's store copied fresh per session, opened read-only, hashed before and after.

### Sync cost

gthb's sync is a one-time cost, measured and reported apart from the questions: GitHub requests, minutes and the
store's size per repository. Question time for row C starts with a synced store, the way a user meets it on the
second day.

## Scoring

- **Blind**, with [score.sh](../../agents/source-coverage/score.sh): a random letter per answer sheet, one rule for
  every row, tool names masked.
- **The judge is frozen before data**: the judge prompt and the source rule ("an answer counts as correct with source
  when it names the PR, commit or comment URL, or its number and repository") are committed and hashed before agent 1
  writes the first key. A second judge from another model family (OpenAI through `codex exec`) scores the same
  sheets; disagreements go to the owner.
- **Per question**: correct with source, correct without source, confidently wrong, no answer; wall time; tokens;
  spend counted from the agent's usage with the cache counted once.
- **Calls from the transcript**, never from processes: every Bash tool call that reaches GitHub or the data (`gh`,
  `gthb`, `git`, `curl`, Python or Node that opens the network or a data file, `rg`, `jq`, `sqlite3`) and every MCP
  tool call. A pipe or `&&` chain counts each such tool it runs.
- **GitHub requests per session**: rows A and B, the sum of every budget in `/rate_limit` (core, GraphQL, search)
  before and after the session, one session at a time per token. Row C runs with no network, so any request fails
  and shows in the transcript.
- **Canary before stage 1**: a scripted session per row tries every way around the count and asserts each is counted:
  a shell builtin read, an absolute path, two commands on one line, a loop, a pipe into `head` or `awk`, `gh api`
  piped into `jq`, `sqlite3` on gthb's store, `curl` to the API, a launcher that starts another binary, an MCP call,
  `git fetch` in the clone (must fail) and WebFetch (must be refused).
- Two transcripts per row are read before scoring, for refused commands, permission prompts and empty results.
- Before a number leaves the run folder: every table is recounted by a committed script from the per-question rows,
  and the reviewer recomputes 3 headline numbers by hand.

## Hypotheses and decisions

Written now, before any data. **H1 is the primary metric.** A difference of 1 or 2 questions is a tie.

| Id | Hypothesis | Measure (numerator / denominator) | Passes when | If it passes | If it fails |
| --- | --- | --- | --- | --- | --- |
| H1 | gthb answers the history families better | correct with source / main questions in Q1, Q2, Q7, Q10, Q13, Q14 (at most 12) | gthb ≥ best of A and B + 3 | slice 4 and 5 go ahead | the losing families go to the gthb backlog before slice 4 |
| H2 | gthb needs fewer calls | median tool calls per main question | gthb ≤ half of the better of A and B | no change | the skill and output are audited first (the wcat `--limit` lesson) |
| H3 | gthb is not worse on the simple families | correct with source on Q5, Q15, Q16 (at most 6) | gthb ≥ best of A and B − 1 | no change | the lost family is a bug to fix before release |
| H4 | gthb makes no GitHub calls at question time | failed network calls in row C transcripts / row C sessions | 0 | no change | a bug |

Wall time and tokens are reported without a threshold: they depend on the provider.

## Stages

Each stage runs every ranked row, then the ceiling, and starts only when a review file says go.

| Stage | Questions per row | Go when |
| --- | --- | --- |
| 0 | none (free) | pins written; the contestant audit (output size, help, skill hints that push more calls; the same table for every row) done and any gthb flaw fixed and released; export, sync, data checks, admission gates and canary pass; judge frozen; this design reviewed and seen by the owner |
| 1. Pilot | 2: one Q13 release question on cli/cli (who wrote what, when, across many PRs) and one Q16 question on cli-core about an issue closed and then replaced by another (an old and a new version) | the skill reached row C's agent in the transcript; no refused command; every call counted; the canary rules held |
| — | independent review of the pilot by an agent that did not build the round, given the harness, transcripts and data | its findings fixed and the pilot rerun |
| 2 | 5 | as stage 1, and no row has a setup failure |
| 3 | 15 | as stage 2, and the two judges agree on at least 90% of answers |
| 4 | the rest of the main set, the no-answer set and the variants | as stage 3 |

## Cost per stage

To be filled from a measured pilot session and told to the owner **before the first paid call**
([runbook, section 2](../../../docs/dev/BENCHMARK-RUNBOOK.md#2-price-and-place-it)). A stage over $10, or a total over
the cap, needs the owner's yes. Sessions are 4 rows (3 ranked and the ceiling) × questions.

| Stage | Sessions | Tokens per session | Provider and subscription | Cost | Wall time | GitHub requests |
| --- | --- | --- | --- | --- | --- | --- |
| 0 (sync, export, canary) | 4 canary | | | | | |
| 1 pilot | 4 × 2 = 8 | | | | | |
| 2 | 4 × 5 = 20 | | | | | |
| 3 | 4 × 15 = 60 | | | | | |
| 4 | 4 × (main − 22 + 4 + 9) | | | | | |
| Judging (2 judges) | | | | | | none |
| **Total** | | | | | | |

## Needs from the owner before stage 0

- Which subscription or API key the agent and judge stages may use, and the round's cap.
- A read-only GitHub token from a test account, for rows A, B and the sync.
- A yes on the two repositories, or a swap.

## Not covered

- Private repositories and organisations with many repositories: questions without `repo:` across 20 repositories
  are measured only on synthetic data ([schema-sqlite](../schema-sqlite/README.md)).
- Rebase-merge projects, unless the review adds one.
- Projects v2 boards (Q18): after slice 4. Review requests for the user (Q12).
- Write operations: gthb is read-only.
