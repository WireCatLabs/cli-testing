# Design: the agent-answers round on the shipped npm packages

Written 2026-11-30, before any session of this round. Status: **stages 1 and 2 done over MCP and Bash,
waiting for the owner**. Results go into [README.md](README.md) as a new section; this file stays as the
pre-registration, and a change after data is an amendment at its end.

## Why

cli-core [#3462](https://github.com/WireCatLabs/cli-core/pull/3462) cut `<cli>_tools_search` answers from 67,000 to
306,000 characters down to 900 to 6,600 ([tools-search-size](../../mcp/tools-search-size/README.md)). Before the
cut, Claude Code saved the big answers to a file, so the agent never saw them.

The agent run that measured this already exists: the before, after and after2 rounds on this page's
[README](README.md). On the same 50 LifeBench questions on Haiku 5.5, wcat over MCP went from a median of 27.5 tool
calls and 169 of 173 searches saved to a file (before) to 9 calls and 0 saved (after2). It passed the owner's rule.

Three things that round did not cover:

1. **The packages were never the shipped ones.** after and after2 ran unreleased tarballs: cli-core from the
   `release/agent-answers` branch, wcat 1.0.0 plus one commit, and files-cli 0.2.0. Users now get `@wirecat/wirecat`
   3.3.0, `@wirecat/files-cli` 0.4.0 and cli-core 3.4.1 (`npm view`, 2026-11-30, none deprecated).
2. **Bash never ran on the after2 code.** The README says so.
3. **The Haiku confirmation case on MAX**
   ([model-choice](../model-choice/README.md#the-confirmation-case-on-haiku-max-2026-11-28)) uses the owner's real
   account. That is out of scope here, and it stays under "not measured".

**The question:** do the shipped packages keep the after2 result? Over MCP: no `tools_search` answer saved to a file,
a path at most as long as after, and no fewer correct answers than before. Over Bash: no worse than before.

**The decision it feeds:** whether the docs and the next posts may say "the cut is in the release, and agents over
MCP take about a third of the calls they took before", or whether something between after2 and 3.3.0 undid it and
needs a fix before the claim.

**What this round cannot say:** wcat moved from 1.0.0 to 3.3.0, so many changes ride along with the cut. The round
measures the shipped product against before, not the cut alone. after2 already isolated the cut.

## Contestants

| Row | What the agent has | Package |
| --- | --- | --- |
| `wcat-mcp npm` | only `wcat mcp serve`, as `claude mcp add wcat -- wcat mcp serve` attaches it. Read stays, so the agent can open a saved answer. Bash, Glob, Grep, Write, Edit, NotebookEdit, `wcat_write`, WebSearch and WebFetch are denied. | wcat 3.3.0 (its own cli-core 3.4.1, cli-base 3.0.0) |
| `wcat-bash npm` | `wcat` and `files` in Bash, as a global install gives them. WebSearch and WebFetch are denied. | wcat 3.3.0 and files-cli 0.4.0 (its own cli-core 3.4.0, cli-base 2.1.0) |
| `wcat-mcp before`, `wcat-bash before` | the rows already measured, 2026-11-29 | wcat 1.0.0, files-cli 0.1.0 |
| `wcat-mcp after2` | reference only, not re-run | branch builds |

There is no rival here. This round compares one CLI with itself, so the "rivals are tools people use" rule does not
apply. The setups are the ones in [README.md](README.md#design-fixed-before-the-first-run), unchanged.

### As shipped: two cli-cores, as two global installs

files-cli 0.4.0 pins cli-core 3.4.0 and cli-base 2.1.0. wcat 3.3.0 pins cli-core 3.4.1 and cli-base 3.0.0. No
files-cli release pins 3.4.1 (`npm view @wirecat/files-cli@<v> dependencies`, 0.1.0 to 0.4.0).

- **One override does not work.** `--override @wirecat/cli-core=3.4.1` dedupes cli-core, which then loads files'
  cli-base 2.1.0 for wcat as well. Every wcat command then crashed with `internal_error` / `command.crashed` (checked
  2026-11-30, offline). wcat 3.3.0 installed alone ran. Filed as
  [files-cli#22](https://github.com/WireCatLabs/files-cli/issues/22).
- **So the round installs both without an override**, the way `npm i -g` gives each package its own tree. npm then
  nests wcat's cli-core 3.4.1 and cli-base 3.0.0 under `@wirecat/wirecat/node_modules`, and files uses cli-core 3.4.0.
  `run.py prepare --as-shipped` accepts this pairing and writes both versions into `store.json`.
- The cost: two cli-cores, a patch apart, open one store. `prepare` starts wcat first: wcat 3.3.0 (cli-core 3.4.1)
  moved the store to schema 80, and files 0.4.0 (cli-core 3.4.0) then read it with no schema warning. In `store.json`
  the field `cli-core` is files' copy (3.4.0) and `wirecat cli-core` is wcat's (3.4.1). 3.4.1 changed messenger search
  and meetings reads, not notes ([cli-core v3.4.1
  release](https://github.com/WireCatLabs/cli-core/releases/tag/v3.4.1)).
- The MCP row runs only wcat, so this matters only for Bash.

## Data and questions

- **The same slice as before**: the 50 LifeBench questions of the model comparison
  ([sample.json](../model-choice/sample.json), seed 20261128), persona `fenghaoran`, 4,986 synthetic public records.
  The questions are LifeBench's own, written in English: clean and synthetic, not the way the owner asks
  ([AGENT-TESTS.md](../../../docs/dev/AGENT-TESTS.md)). That is acceptable here because the round compares a CLI with
  itself, and every conclusion will say "on LifeBench's clean questions".
- **The store**: a fresh copy of the model comparison's memo 0.154.0 store, converted as in the before round. This
  is a copy of the before store, not a new build, so the rule "no store build over pilot size" is not touched. The
  copy is already made: `/var/tmp/wcat-lb1/stores/wcat-npm` (about 310 MB).
- **Size against context**: the 4,986 records are 4.3 MB on disk, which is about the same as Haiku 5.5's 1M-token
  context. The MCP agent has no shell. **The Bash agent could open the store itself**: the sandbox mounts the store
  at its real path, `/usr/bin/sqlite3` is there, and the launchers in `/opt/wcat-bin` show the path (found by the
  review). No session of the before, after or after2 rounds did so: the new scan below finds 0 in their 200
  transcripts. From this round, a Bash or Read call that names `sqlite3`, a state folder or the store path sets the
  row's `store_bypass` flag, and a flagged session stops the stage.
- **Data checks**: the LifeBench data has not changed since the before round, and that round ran its checks. None
  run again (a deviation from AGENT-TESTS "before every stage": the data is the same files).

## The frozen judge

[judge.py](../lifebench/judge.py): LifeBench_eval's prompt ([judge-prompt.txt](../lifebench/judge-prompt.txt)),
`deepseek-chat` on DeepSeek's API, three votes, stopping at a majority. This is the judge of the before, after, after2
and model-choice rounds. `judge.py` and its prompt last changed in commit `d7cbf266` (#433), before all of them. A new
judge would break the comparison with before.

The data is synthetic and public, so a non-Anthropic judge is allowed. It also keeps a Claude judge from grading
Claude.

**Gap from the runbook: no second judge from another model family.** The before round had none, and a second judge
only here would make the rows unequal. If the owner wants one, it would be OpenAI on the questions whose verdict
changed, and it would be reported beside the DeepSeek verdicts, not instead of them.

## Metrics, counted from the transcript

The same code as the before round ([run.py](run.py) `report`, over Claude Code's `stream-json` transcripts):

- **Correct** out of the questions in the stage, and the weighted score (judge, blind to the setup: the sheet holds
  only the question, the reference and the answer).
- **Tool calls**: the `tool_use` blocks in the transcript, median per session. One Bash call counts once, with or
  without pipes or loops. The metric counts every tool call, not only memory calls, so no wrapper can be bypassed
  and no canary session is needed (a deviation from runbook 3.5, named here).
- **Answers saved to a file**: tool results that Claude Code replaced with "Output has been saved to" or "Output too
  large", per kind of call. Counted separately for `wcat_tools_search`.
- Also reported, but they decide nothing: failed tool calls, characters of tool answers (produced and in context),
  seconds, and Claude Code's `total_cost_usd`.

## Stages and rules, written before data

The order: this design, then the independent review (done, see below), then the owner's look, then stage 1.

| Stage | Questions per setup | Sessions | Which |
| --- | ---: | ---: | --- |
| 1, the pilot | 2 | 4 | `fenghaoran-q026`, `fenghaoran-q326`, the harness's pilot pair |
| 1, MCP only (the owner's choice) | 2 | 2 | the same pair, `--setups wcat-mcp`: the 2 sessions first approved |
| 2 | 6 | 12 | the next 5 of batch 1, plus q062 (below) |
| 3 | 15 | 30 | the next 15 in sample order |
| 4 | 27 | 54 | the rest of the 50, so the totals compare with before |

**Why the pilot keeps q026 and q326.** They are the pilot pair of the before, after and after2 rounds, so the rows
compare one to one. q326 is the long path: 29 calls over MCP before, 10 after2. Both were right in every earlier
round, so the pilot checks the mechanics, not correctness.

**Stage 1 go, every line must hold:**

- The pilot sessions of each setup that runs (4, or 2 for MCP only) end cleanly: no `is_error`, no harness
  problem, no scan flag (answer key, network, token, store bypass), and `init.model` is `claude-haiku-5-5`.
- The MCP init shows the `wcat` server connected with its tools. Every session calls wcat at least once.
- Input parity: each session's init tool list equals the before session's on the same question and setup, apart
  from the wcat tools' own names and descriptions. The prompt, `system.txt`, `mcp.json` and the denied tools come
  from code unchanged since the before round. A free check on 2026-11-30 found `system.txt` and `mcp.json` the same
  as in `runs/<setup>-before/work/fenghaoran-q026`.
- 0 `wcat_tools_search` answers saved to a file.
- Calls per session at most as in the after round on the same question (after2 made 7 and 10):
  - MCP: q026 ≤ 7, q326 ≤ 22;
  - Bash: q026 ≤ 5, q326 ≤ 8 (before: 4 and 5; after: 3 and 8).

  A session over its limit is a no-go until its transcript is read and the review file explains it.
- Every pilot transcript read by hand before any stage 2 call. Each refused command and each empty result is listed in
  the stage review file.

If the owner picks the MCP-only pilot, Bash joins a later stage only after its own 2-session pilot passes this same
list.

**Stages 2 to 4.** Each starts only when a review file for the stage before says go. Each stops on any of these: an
error, a scan flag, an MCP session that never reached wcat, a second `tools_search` answer saved to a file in the
round, or 3 failed tool calls in a row in a session. The first saved answer does not stop the stage. Its transcript
is read, the cause goes into the review file, and the round goes on, since the rule below allows one.

Stage 2 also adds q062 to its 5 questions. q062 is a question whose verdict changed between runs in both earlier
reruns, so it tests the path on a hard case. It counts in stage 2. It sits in stage 4's range of the sample, so
stage 4 leaves it out and runs 27 questions, not 28.

**The pass rule after stage 4 (50 questions)** is the one the before round fixed, per setup against `before`:

1. correct ≥ before (42 / 50 for both setups), with the noise rule: when the result is 1 or 2 below, the questions
   whose verdict changed run twice more in both packages, and each verdict becomes the majority of three. A drop of 3
   or more fails without a rerun;
2. median tool calls ≤ before (MCP 27.5, Bash 6).

**And the question of this round**, over MCP only: the after2 result holds when all three are true over the 50
sessions:

- at most 1 `tools_search` answer saved to a file (after: 1, after2: 0);
- a median of ≤ 13 calls (the after round);
- correct ≥ 42 in the main run, or ≥ 44 by majority of three after the noise rule (after2: 44 and 44).

**A `tools_search` with no words counts.** wcat 3.3.0's listing with no words is 33,305 characters of text plus a
`structuredContent` copy of about the same size (offline probe above). That may come close to Claude Code's limit for
saving an answer to a file. No session of after or after2 sent a search with no words (0 calls). The one saved answer
in after was a `search all` with `limit` 100, not a listing. If such a listing is saved to a file, it counts toward
the limit above, because that is what a user gets. It is also reported on its own line, and the stage 1 read-through
notes every call with no words and its size.

When the path holds and correctness is between pass rule 1 and after2, the claim covers the path only. Anything in
between is reported as it is: 13 or fewer calls but not the 9 of after2 is "holds, with a longer path than after2".
Over 13 calls, or 2 or more saved answers, means "does not hold", and the next step is a transcript diff against
after2, not a claim.

## Commands

From `performance/agents/agent-answers`. Big output goes under `/var/tmp/wcat-lb1`. Check `free -g` and
`df -h /home /var/tmp` first. Do not run `run.py all`: after a passing pilot gate it goes straight on to the other 48
questions.

```sh
# free, done 2026-11-30: install both packages as shipped, copy and convert the store, warm it up
python3 -I run.py prepare --name npm --as-shipped --pkg @wirecat/wirecat@3.3.0 --pkg @wirecat/files-cli@0.4.0

# stage 1, paid: 2 questions per setup on the owner's chosen subscription, 1 worker so no search hits the 2 s limit
python3 -I run.py answer --name npm --pilot --workers 1
python3 -I run.py gate --name npm           # free: errors, scan flags, wcat reached
python3 -I run.py judge --name npm          # DeepSeek, paid, cents
```

`gate` checks the mechanical lines of the stage 1 go list. The call limits, the saved answers, the init tool list
and the transcripts are read from `runs/<setup>-npm/rows` and `raw` by hand into the stage review file. `report`
needs all 50 questions, so it runs after stage 4: `python3 -I run.py report --names before,npm`.

Stages 2 to 4 need the question ids of each stage. `run.py answer` takes only `--pilot` or all 50, so before stage 2
it gets an `--ids` option, reviewed like any other harness change. Already-answered ids are kept, not asked again, so
each stage adds to the same run folder.

Four harness changes came with this design. All are free, and the review read them:

- `../lifebench/claude_lifebench.py` imported `claude_locomo` and `provider_retrieval` from
  `/var/tmp/wcat-p1/harness`, which is no longer on disk. So the committed harness could not start from a clean
  checkout. It now finds `provider_retrieval` in `../knowledge-graph-memory`. It goes on without `claude_locomo`
  only for the wcat setups, and every other setup stops with a message naming the file.
- `run.py prepare --as-shipped`, as above.
- `claude_lifebench.py` `scan` adds `store_bypass` to each row, and `run.py` counts it as a scan flag and a pilot
  stop. A row from an earlier round has no such field and counts as not flagged.
- `run.py gate --name <name>` runs the pilot gate alone, which before ran only inside `all`. Its Bash check of
  "reached wcat" now reads the agent's own Bash commands, not any text in the transcript (the before, after and
  after2 pilots still pass it).

Free checks already done on the prepared package and store (2026-11-30):

- the sandbox preflight (`memo_ready`) passed for both setups: wcat 3.3.0 and files 0.4.0 started inside bubblewrap,
  `search all` found `document:887` by words and by meaning, and `notes show` returned it;
- `wcat mcp serve` on an empty throwaway home, `DBUS_SESSION_BUS_ADDRESS=disabled:`: three tools, and `tools_search`
  answers of 2,608 to 5,479 characters of text for four task queries. The listing with no words was 33,305
  characters. Each answer also carries a `structuredContent` copy of about the same size.

## Price

Claude Code's own `total_cost_usd`, at Haiku 5.5 list price. Haiku 5.5 costs $0.10 per million input tokens and
$0.50 per million output tokens, for prompts up to 100K tokens; a 1-hour cache write is twice the input price and a
cache read a tenth of it. This matches the before-round rows by hand: after2 q026 has 18,202 cache-write, 117,100
cache-read and 1,021 output tokens, which comes to $0.0053. The cache is counted once.

**Stage 1, measured on the same 4 question-and-setup pairs in the after2 and after rounds:**

| Session | Tokens: input / cache write / cache read / output | List price |
| --- | --- | ---: |
| MCP q026 | 10 / 18,202 / 117,100 / 1,021 | $0.0053 |
| MCP q326 | 16 / 27,517 / 227,581 / 2,837 | $0.0092 |
| Bash q026 | 8 / 11,239 / 92,577 / 840 | $0.0036 |
| Bash q326 | 16 / 23,569 / 241,206 / 2,948 | $0.0086 |
| **Stage 1, both setups** | **about 767,000 tokens, 678,000 of them cache reads** | **about $0.03** |
| **Stage 1, MCP only** | **about 394,000 tokens, 345,000 of them cache reads** | **about $0.015** |

The worst case, if every session cost as much as the dearest seen in the before and after rounds (MCP $0.218,
Bash $0.038), is about $0.51. The hand check above holds only for prompts up to 100K tokens; a long session pays the
higher rate past that, which `total_cost_usd` already includes. The judge adds about $0.01 at DeepSeek's list price.

**Later stages**, from the mean session of after2 (MCP: $0.0186, about 349,000 tokens) and of after over Bash
($0.0075, about 240,000 tokens):

| Stage | Sessions | Tokens | List price, agent | Judge |
| --- | ---: | ---: | ---: | ---: |
| 2 (6 per setup) | 12 | about 3.5 million | about $0.16 | about $0.02 |
| 3 (15 per setup) | 30 | about 8.8 million | about $0.39 | about $0.05 |
| 4 (27 per setup) | 54 | about 15.9 million | about $0.70 | about $0.08 |
| the noise rule, if it fires | up to 24 | up to 8 million | up to $0.45 | up to $0.04 |
| **all 50, both setups** | 100 | about 29 million | **about $1.31** | about $0.15 |

On the owner's Claude Code subscription the harness bills nothing. Each session signs in with his Claude Code login,
read in-process from its credentials file, and uses up his plan's limit. The before rounds ran that way
(`apiKeySource: none`). Running on an API key would need a small harness change: the session would get
`ANTHROPIC_API_KEY` from the keyring instead of the login token. The key would then pay the list price above.

Time: about 1 to 2 minutes for stage 1 with 1 worker, and about 30 minutes for all 50 with 2 workers.

## Runbook checks not run, and why

- **No canary session** (runbook 3.5): the metric counts every tool call in the transcript, so a pipe or a loop
  cannot hide a call. The direct store reads that a canary would look for are caught by the `store_bypass` scan,
  tested offline on a fake `sqlite3` call and on the 200 earlier transcripts (0 flagged).
- **No score gates with an answer-key and a no-memory agent** (runbook 3.2): the judge and the questions are those of
  the before round, which was validated ([judge-validation.json](../lifebench/judge-validation.json)). Nothing in
  them changed.
- **No data checks before each stage** (AGENT-TESTS): the data is the same files as before.
- **No second judge**: see the judge section.
- **Provider quota** (runbook 3.7): only the owner can see his plan's remaining usage. Before each stage he checks it
  in Claude Code (`/usage`) and says go. A session cut by a usage limit is a harness problem, rerun, never scored.
- **Disk**: output stays under `/var/tmp/wcat-lb1` like the earlier rounds. That folder is on `/` (54 GB free on
  2026-11-30), not on `/home` (90% full). Check `df -h /` before each stage. The scheduler rule of under 2 GB free
  applies.

## Not measured

- The cut alone: wcat 1.0.0 to 3.3.0 carries more than the cut, and after2 is the round that isolated it.
- The MAX confirmation case (real account), the owner's way of asking, real data, other CLIs, writes.
- Other models than Haiku 5.5, other hosts than Claude Code (2.1.332, the same as the before round).
- A second run of the whole set: the noise rule stands in for it.

## Independent review

2026-11-30, by an agent that did not write this design, given the design, the runbook, AGENT-TESTS, the harness diff
and the earlier rows. Nothing blocking. It recomputed the stage 1 tokens (766,687, 678,464 of them cache reads), two
session prices, and checked that the cache is counted once. Its should-fix findings, and what changed:

1. A stop on the first saved `tools_search` answer contradicted the rule that allows one: the first one now means
   "read and explain", the second stops.
2. The pilot's call limits came from before (10 and 29) and would pass a broken cut: now the after round's values,
   with Bash limits added.
3. The pilot questions are easy, as runbook 3.6 warns: kept for the one-to-one comparison, and q062 joins stage 2.
4. The Bash agent could open the store with `sqlite3`: the data section says so, and the new `store_bypass` flag
   stops a stage.
5. Input parity was missing: `system.txt` and `mcp.json` were checked against before, and the init tool list is a
   stage 1 go line.
6. The harness guard ran after `mcp()` and would crash other setups with a TypeError: moved to the top of `ask`.

A second pass on these fixes found nothing blocking. It asked for two more changes, both made. The go list now
covers an MCP-only pilot, and Bash then needs its own 2-session pilot. The bypass scan now covers Read calls too.

Minor ones, fixed: the worst-case price ($0.51, not $0.35), the named deviations section, correctness in the "holds"
rule, which package migrated the store, the `store.json` field names and the disk.

## Amendments

- 2026-11-30, before stage 1: the owner chose the MCP-only pilot (2 sessions), his Claude Code subscription (never an
  API key) and the DeepSeek judge. Stage 1 ran with `--setups wcat-mcp --workers 1`. Its answers were judged straight
  with `judge.py` into a separate file, `judge/agent-answers-npm-pilot.json`, because `run.py judge` covers both setups
  and expects all 50 answers. Result: [review-npm-stage1.md](review-npm-stage1.md).
- 2026-11-30, before stage 2: `run.py answer --ids` asks one stage's questions. It refuses an id outside the 50 or
  together with `--pilot`, and it drops a repeated id. It was reviewed by a fresh agent, and both of its fixes were
  made. The owner then approved MCP stage 2 and the Bash pilot on the subscription, and stage 2 ran on its 6
  questions. Result: [review-npm-stage2.md](review-npm-stage2.md).
- 2026-11-30: the owner approved Bash stage 2 on the same 6 questions. Result: the same review file.
