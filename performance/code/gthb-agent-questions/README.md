# gthb against `gh` and GitHub's MCP server: the design

**Status: design, not run. It runs after gthb slice 3 (commits) ships.** Nothing below is a result. The round follows
[BENCHMARK-RUNBOOK.md](../../../docs/dev/BENCHMARK-RUNBOOK.md) and [AGENT-TESTS.md](../../../docs/dev/AGENT-TESTS.md):
design, an independent review, the owner's look, then a 2-question pilot.

Written 2026-12-01 from section 11 of the gthb plan (`plans/2026-12-01-github-cli/plan.md` in the private docs
repository). The plan puts results under `performance/github/`. This page lives under `performance/code/` beside the
[schema measurement](../schema-sqlite/README.md), because gthb stores code history in cli-core's provider-neutral
`code_*` domain.

## Why it will be run

gthb (`@wirecat/github-cli`) keeps a local, linked copy of a repository's pull requests, reviews, comments, commits,
releases and issues. The bet in the plan is that an agent answers code-history questions ("who changed `src/auth/`
in the last 3 months, and why?", "which agent PRs were reverted within a week?") in one or two commands, with no
GitHub calls. Today an agent asks `gh` or GitHub's MCP server one call at a time. GitHub's search API stops at 1,000
results and 30 requests a minute
([search rate limits](https://docs.github.com/en/rest/search/search?apiVersion=2022-11-28#rate-limit), read
2026-12-01).

The question: on the plan's 19 questions, asked the way a developer asks them, does an agent with gthb answer
correctly more often, with fewer tool calls and less time than an agent with `gh` or with GitHub's MCP server?

The decision it feeds: whether gthb's next work goes to more sources (slice 4 projects, slice 5 cross-source) or back
to the questions where it loses. A loss on one question family (for example releases, Q13) goes to the gthb backlog
with that family named.

## Contestants

Each contestant is pinned on the day of stage 0 and frozen for the whole round
([as it ships](../../../docs/dev/BENCHMARK-RUNBOOK.md#1-before-any-data)). A later release is a new row and an
amendment, never a swap.

| Row | Tools the agent has | How it ships | Ranked |
| --- | --- | --- | --- |
| A. `gh` | `gh` (latest release on stage 0), `git` in the clone | `gh` with a read-only token; no skill (it ships none) | yes |
| B. GitHub MCP | GitHub's MCP server ([github/github-mcp-server](https://github.com/github/github-mcp-server)), `git` in the clone | `--read-only`, its default toolsets (`context, repos, issues, pull_requests, users`, per its README on 2026-12-01). The toolsets are a setting a real user changes, so the review decides whether the `git` toolset is added; whichever is chosen is written into the round config | yes |
| C. gthb | `gthb` (the release that ships slice 3), `git` in the clone | its default skill, synced before the session (section [Sync cost](#sync-cost)), `repos add --path` linked to the clone | yes |
| Ceiling | the clone with `git`, `rg`, `jq`, Python, and a full JSON export of the repository's issues, PRs, reviews, comments and releases | not a tool people use | **no** |

Why each:

- `gh` and the MCP server are what a developer's agent uses today for GitHub (plan, section 1). Steampipe and
  github-to-sqlite are left out: the first reads the live API on every query, the second has no agent interface; the
  review may add github-to-sqlite with its SQLite file as a fourth row.
- **Every row works inside a clone of the repository.** That is the real situation: an agent runs in the user's
  checkout. Q8 and Q9 need `git log -L` and `git blame` in every row (the plan routes them through the clone).
  The clone is read-only, made with `git clone` on the freeze day, and never fetched during the round.
- **The ceiling is labelled "ceiling, not a tool people use"**, is never ranked, and a gap to it is never called a
  loss. A clone alone holds no PRs or reviews, so the ceiling also gets a full export, made once with the REST API
  on the freeze day.

## Repositories

Public repositories only. No private repository and no data of the owner's.

| Repository | Size (GitHub GraphQL, 2026-12-01) | Why |
| --- | --- | --- |
| [WireCatLabs/cli-core](https://github.com/WireCatLabs/cli-core) | 3,770 commits on `main`, 3,483 PRs, 59 issues, 26 releases | Squash merges only (the repository allows squash and nothing else; the last 100 merged PRs all have one-parent merge commits). Many PRs are written by coding agents and carry `Co-Authored-By` trailers, so Q3 and Q10 have real answers. Tickets live elsewhere, so Q13 "by ticket" is mostly empty: a fair test of saying "none" |
| [cli/cli](https://github.com/cli/cli) | 12,714 commits on `trunk`, 4,899 PRs, 6,782 issues, 213 releases | `gh` itself: a large, long-lived project with linked issues and many releases. Merge commits dominate (92 of the last 100 merged PRs have two parents). It is `gh`'s and the MCP server's home ground, so a gthb win here is not one picked for it |

Neither repository uses rebase merges much, and the schema measurement found that a rebased commit is the hard case
for Q8 and Q9 ([schema-sqlite](../schema-sqlite/README.md#what-it-showed)). The review decides whether to add a
rebase-merge project as a later stage, with its own question. `nodejs/node` was considered for that and left out of
the first round: a full gthb sync of its PRs would take many hours inside GitHub's 5,000 requests an hour.

A WireCat repository could favour gthb if its question writer knew it. Questions are written as below, by agents
that see only the source, and the owner rejects any that use inside knowledge.

## Questions

The plan's Q1–Q19 are question **families**, not the wording. For each repository, each family gets one question
written from a real fact in that repository. Q18 (Projects v2 boards) is left out: it lands in slice 4. Q15 and Q16
stay, though they are mostly issue and README questions. That is 18 families × 2 repositories = 36 main questions,
plus the variants below.

How a question is written ([AGENT-TESTS.md](../../../docs/dev/AGENT-TESTS.md#questions)):

1. Agent 1 picks the source fact (a PR, a commit, a review comment, a release) and writes the key: the answer and
   the GitHub URLs that prove it.
2. Agent 2 sees only the source and style samples of the owner's real prompts, and writes the question the way the
   owner asks: a full sentence, often unsure, often asking for a judgement.
3. Agent 3 adds the errors: a misspelled login, a wrong month, a path half-remembered.
4. The owner rejects any that do not sound like him.

Every set covers on purpose:

- questions that name no repository, PR number or path ("the PR where we moved auth to sessions, who reviewed it?");
- a mangled login or a name close to another contributor's;
- words with two meanings in the data ("release" as a GitHub release and as a word in a PR title);
- a detail the user misremembers (the wrong release, the wrong month);
- tasks that need many PRs or commits (Q7, Q11, Q14);
- 4 questions with no answer in the data, so a made-up answer shows as confidently wrong;
- forms: 3 keywords, a vague list, a long dictation without punctuation, a mixed Russian and English sentence;
- 3 facts asked in 3 wordings each, scored apart from the main set.

**The keys are frozen at a cutoff.** Rows A and B read live GitHub, and the repositories keep moving. Every question
is about a fact that holds before the freeze day, says so when it is about recent time ("in the 3 months before
1 March"), and is checked again on each run day. A key that changed is re-keyed or dropped before scoring, for every
row alike.

## Data checks

As code, run before every stage; a failure stops the stage ([AGENT-TESTS.md](../../../docs/dev/AGENT-TESTS.md#data)):

- Each key's evidence URL resolves and still says what the key says.
- The archive is too big to read whole: for each repository, the export's size in records and tokens against the
  agent model's context window is written into the round config. cli/cli's issues and PRs alone are over 11,000
  records.
- Input parity: gthb's store holds every PR, review, comment, commit and release of the export, compared record by
  record by id ([runbook, step 3](../../../docs/dev/BENCHMARK-RUNBOOK.md#3-pilot-then-review-then-scale)). A gap
  is gthb's real coverage and is reported, not patched by hand.

## Setup

- **Agent**: Claude Code, one model for every row, `claude -p`, a fresh config folder and home per session. The
  provider and subscription are the owner's choice (NEED below), recorded on every row.
- **Prompt**: the question plus one line naming the tool and where its instructions are. No search procedure.
- **Same environment**: one `TZ`, the same clone path, the same Claude Code settings. A row sees only its own tool:
  row C has no `gh` and no GitHub token at question time; rows A and B have no gthb store. The environment, mounts
  and prompt are diffed per row before stage 1.
- **GitHub sign-in**: a dedicated read-only fine-grained token for public repositories, from a test account. Never
  the owner's account or his own `gh` login. Row C's sync uses the same token.
- **Stores**: gthb's store copied fresh per session and opened read-only; hashed before and after.

### Sync cost

gthb's sync is a one-time cost, measured and reported apart from the questions: GitHub requests, minutes and the
store's size per repository. Question time for row C starts with a synced store, the way a user meets it on the
second day.

## Scoring

- **Blind**, with [score.sh](../../agents/source-coverage/score.sh): a random letter per answer sheet, one rule for
  every row, tool names masked.
- **The judge is frozen before data**: the judge prompt and the source rule ("an answer counts as correct with
  source when it names the PR, commit or comment URL, or its number and repository") are committed and hashed before
  agent 1 writes the first key. A second judge from another model family (OpenAI through `codex exec`) scores the
  same sheets; disagreements go to the owner.
- **Per question**: correct with source, correct without source, confidently wrong, no answer; wall time; tokens;
  spend.
- **Calls from the transcript**, never from processes: each Bash tool call that runs `gh`, `git` or `gthb`, and each
  MCP tool call, is one call; a pipe or `&&` chain counts each tool it runs. GitHub API requests per session are
  counted too: `gh` and the MCP server from the token's rate-limit `used` value read before and after the session
  (one session at a time per token), gthb from its own `status` (it should be 0).
- **Canary before stage 1**: a scripted session per row tries every way around the count (an absolute path, `gh api`
  piped into `jq`, a loop, `sqlite3` on gthb's store, `curl` to the API) and asserts each is counted.
- Two transcripts per row are read before scoring, for refused commands, permission prompts and empty results.

## Hypotheses and decisions

Written now, before any data. A difference of 1 or 2 questions out of 36 is a tie.

| Id | Hypothesis | Measure (numerator / denominator) | Passes when | If it fails |
| --- | --- | --- | --- | --- |
| H1 | gthb answers the history families better | correct with source / questions, on Q1, Q2, Q7, Q10, Q13, Q14 (12 questions) | gthb ≥ best of A and B + 3 | those families go to the gthb backlog before slice 4 |
| H2 | gthb needs fewer calls | median tool calls per question, all 36 | gthb ≤ half of the better of A and B | the skill and output are audited first (the wcat `--limit` lesson) |
| H3 | gthb is not worse on the simple families | correct with source on Q5, Q12, Q15, Q16 (8 questions) | gthb ≥ best of A and B − 2 | the lost family is a bug to fix before release |
| H4 | gthb makes no GitHub calls at question time | API requests in row C sessions / sessions | 0 | a bug |

Wall time and tokens are reported without a threshold: they depend on the provider.

## Stages

| Stage | What | Go when |
| --- | --- | --- |
| 0 | Free: pins, the contestant audit (output size, help, skill hints that push more calls; the same table for every row), the export, gthb sync, data checks, input parity, canary, judge frozen | every check passes; the owner has seen this design after its review |
| 1. Pilot | 2 questions per row and repository: one Q13 release question on cli/cli (many PRs, a ticket per PR) and one with no answer | the review file says go: the skill reached row C's agent, nothing refused, every call counted |
| — | Independent review of the pilot by an agent that did not build the round, given the harness, transcripts and data | its findings fixed and the pilot rerun |
| 2 | 5 questions per row and repository | go and no-go checks written before it runs |
| 3 | All 36 plus variants | — |

The ceiling row runs in every stage, last, and is never ranked.

## Cost per stage

To be filled from a measured pilot session and told to the owner **before the first paid call**
([runbook, section 2](../../../docs/dev/BENCHMARK-RUNBOOK.md#2-price-and-place-it)). A stage over $10, or a total over
the cap, needs the owner's yes.

| Stage | Sessions (rows × questions) | Tokens per session | Provider and subscription | Cost | Wall time | GitHub requests |
| --- | --- | --- | --- | --- | --- | --- |
| 0 (sync, export) | — | — | — | $0 | | |
| 1 pilot | 4 × 4 = 16 | | | | | |
| 2 | 4 × 10 = 40 | | | | | |
| 3 | 4 × 36 + variants | | | | | |
| Judging (2 judges) | | | | | | — |
| **Total** | | | | | | |

## Needs from the owner before stage 0

- Which subscription or API key the agent and judge stages may use, and the round's cap.
- A read-only GitHub token from a test account, for rows A, B and the sync.
- A yes on the two repositories, or a swap.

## Not covered

- Private repositories and organisations with many repositories: `repo:`-less questions across 20 repositories are
  measured only on synthetic data ([schema-sqlite](../schema-sqlite/README.md)).
- Rebase-merge projects, unless the review adds one.
- Projects v2 boards (Q18): after slice 4.
- Write operations: gthb is read-only.
