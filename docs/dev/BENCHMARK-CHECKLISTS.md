# Benchmark checklists

Short lists to tick at each step of a benchmark round, and what to do when a check trips. The order of work is in
[BENCHMARK-RUNBOOK.md](BENCHMARK-RUNBOOK.md). How to write questions and data is in [AGENT-TESTS.md](AGENT-TESTS.md).
The prompts for the agents that run, review and write up a round are in [BENCHMARK-PROMPTS.md](BENCHMARK-PROMPTS.md).

The worked example is memory round 2 (memory-r2) in the wcatbench harness: an agent answers questions from a
synthetic personal archive through WireCat, rival memories and a raw export (the ceiling row). The gate names (G0 to
G10) are that harness's. Another round keeps the lists and maps the gates to its own.

## Why this page exists

Each line below stops a mistake that already happened, or the class of mistakes behind it. In memory-r2 at 1x:

- OpenViking ran without its embedder in 79 sessions. Its search fell back to grep, and the scores looked normal. Only
  a scan of the transcripts found it.
- Mem0 ran with its own extraction off, and OpenViking with a smaller embedder and English summaries of Russian data.
  Both rows were set aside as unranked pilots.
- A key named the owner as the author of his own payment note. A question said «сегодня» (today) while the session
  clock was another day. A key demanded the whole answer when the question asked for a part.
- The no-memory row searched the web before the network was closed.
- WireCat handed a Telegram record to a CLI that was not signed in inside the bench. A real install has it signed in.
- A cleanup stopped the model server that a later stage needed.
- A draft post quoted numbers from a run that a recount had since changed.

Each class has an id (C1 to C15). The tables at the end give the mechanical check and the checklist lines for each,
and where this round stands on the practices of published benchmarks
([practices](#practices-from-other-benchmarks-adopted-for-10x-or-rejected)).

## The mistake classes

| Id | Class | Example from memory-r2 |
| --- | --- | --- |
| C1 | The declared configuration differs from the effective one | Embedder down, an env var ignored, Mem0 extraction off, memo on a non-default model, a binary from `PATH` |
| C2 | A degraded path still gives plausible output | OpenViking fell back to grep and still answered |
| C3 | A key or a question differs from the data or the session clock | Owner as author, «сегодня» in a question, an "unanswerable" question with an answering record |
| C4 | The judge grades the wrong thing | The whole key instead of the required parts, a rule invented mid-scoring, one answer per sheet |
| C5 | A contestant sees more than its store | Web search, files outside the tool, a dump saved to scratch and read for free |
| C6 | A step has no liveness check | A data writer that loops, a stalled session nobody sees |
| C7 | The bench lacks what a real install has | A hand-off to a CLI that is not signed in |
| C8 | A number has no provenance | A post quotes stale counts, a recount changes old numbers silently |
| C9 | A shared resource has an implicit lifetime | A cleanup stopped a model server a later stage needed |
| C10 | A gate cannot fail, or stays "pending" | A check that passes on no data, a judge gate nobody resolves |
| C11 | Memory calls are counted wrong | Parallel calls counted twice, a piped `rg` counted, heredoc reads invisible |
| C12 | Reused sessions no longer match their inputs | A session reused after the question wording changed |
| C13 | The judge sheets give away the row | A tool name left in an answer |
| C14 | Spend is counted wrong or a quota is cached | Cache tokens counted twice, an agent caching "quota exhausted" |
| C15 | Run-to-run noise is read as a change | Pass@5 moved by 3 to 4 of 15 between identical runs |

## 1. Data build

1. The generator runs under the watchdog (`watch.py`), with its output folder as a progress path. A writer that
   loops or hangs stops with exit 124 and writes `STALLED.md`. Give it `--max-minutes` too, for example twice the
   expected time. (C6)
2. The data checks run as code and pass. A failing check stops the build and goes to the owner. (C3)
3. The key lint passes (`stage.py keycheck`, and again before every stage). It fails on a relative time word in a
   question by stem («сегодня», «сегодняшней», «вчерашн…», «на днях», «недавно», «на прошлой
   неделе», «в этом месяце», "today" and the like, while «сейчас» is allowed because update questions ask for the
   current value), a multi-part key (aggregation, multisource, temporal, cancel) with no
   required parts, an unanswerable question whose key cites evidence, an answer with no evidence, and evidence ids
   missing from the data. (C3)
4. Every question has a fixed "now" (an as-of date) that the key is computed from, and the agent sees that date or
   the session clock is set to it for every row, as LongMemEval's
   [run_generation.py](https://github.com/xiaowu0162/LongMemEval/blob/main/src/generation/run_generation.py) passes
   `Current Date`. (C3) (for 10x: the as-of date in the prompt. The key lint covers relative words now)
5. For every kind of record, the exported field that the source rule names holds the value the rule expects. For
   example a payment's author is the counterparty, never the owner. (C3) (for 10x)
6. Every "unanswerable" question is checked for a record that answers it, and every "update" or "cancel" key for a
   later record that contradicts it. Search the whole archive for the key's values and their word forms, not only
   the evidence records. (C3)
7. A second annotator, a person or an agent of another model family that did not write the data, reads every key and
   every source field against its evidence records and signs a review file. Disagreements are settled before
   calibration, as in [SWE-bench Verified](https://openai.com/index/introducing-swe-bench-verified/). (C3) (for 10x)
8. The question bank is versioned. Its hash (keys, questions, key overlay) is printed on every table, and scores of
   different bank versions are never compared. Keep a few questions as a holdout that nobody tuning a contestant
   sees. (C8, C12)
9. Real data never goes in. Style numbers from the owner's archive are totals only.

## 2. Store build, per contestant

1. Write the "at its best" configuration into the round config before the build: version (pinned install, never
   `PATH`), default model of that version, documented retrieval, native ingestion, language settings, extraction
   on or off. Cite the product's own docs or code for each value, with the date read. (C1)
2. A deviation from "at its best" is named in the round config with its reason, and the row is labelled (for example
   "unranked pilot, not at its best"). (C1)
3. Send each rival's exact configuration to its maintainers (an issue or their chat) before the results go out, and
   ask whether it is their best setup. Where the rival publishes a score on a public set, rerun a small slice with
   the bench's adapter and compare. Every public dispute between memory vendors is about rival setup (research,
   section 3). (C1) (for 10x, before rivals are ranked)
4. The build runs under the watchdog. A paid build also has its cost estimate told to the owner first. (C6, C14)
5. Verify the effective configuration after the build, from the running system, not from the config file:
   - The version the binary prints.
   - The embedding model the store used, read from the store or the server log.
   - Extraction or summary settings, read back (Mem0 `infer`, OpenViking summary language on a sample of
     summaries).
   - The record dates: a probe memory carries the dataset's date, not the build date
     ([mem0#3944](https://github.com/mem0ai/mem0/issues/3944)).
   - The record count in the store against the dataset.

   Save the output as the build's evidence next to the store. (C1)
6. Every model server a store needs (an embedder, a reranker) is listed in the round config as a consumer of that
   store, with how the harness starts it. (C9)
7. Smoke test every command the contestant's skill and help name, once each, inside the session jail, on a known
   record. Hand-offs to other CLIs count: `wcat show` on a Telegram record must not stop at a `tg` sign-in. A
   failure is fixed in the bench or named as a handicap on the results page. (C7) (for 10x)

## 3. Before every stage

1. Gate **G0 configuration** passes. The round config's `g0:` block declares one dotted key per line: wcat and tool
   versions, agent commit, model and provider, prompt version and sha256, time zone, judge models and judge-text
   sha256, `mem0.infer`, the OpenViking embedding and VLM. `config.json` in the stage folder records the effective
   values. (C1)
   - A difference from the `g0:` block, or a declared key missing in the stage, always blocks.
   - Rival keys are checked only when that rival runs.
   - Each value is compared with the newest earlier stage that recorded it, so a free-row stage in between does not
     hide a rival change. A blocked stage's `config.json` is marked `blocked` and never becomes the baseline. Folders
     named `aside-*` are skipped.
   - A change since that stage passes only with `stage.py stage … --amendment AM-<n>`, and only for the changed keys
     whose names appear in that amendment's text.
   - `round_config_sha256` is recorded in `config.json` but not compared, because the `g0:` block holds what
     matters. So an amendment names only the `g0:` keys it changes.
   - A rival service that fails to start writes `BLOCKED.md`.

   G0 found a real drift on its first run: the declared prompt hash was stale since a later change added the rivals'
   tool sentences.
2. The **preflight** passes: each row's own search finds a known record through the session's real path (jail, shim,
   relay), the store holds what its build recorded, and no fallback answered. (C1, C2, C9)
3. The key lint passes for these questions (data build, item 3). (C3)
4. No `HALT.md` waits in the run folder. (C10)
5. The canary passed for these rows, and the judge calibration passed for these questions. (C11, C4)
6. The previous stage's review file starts with `verdict: go` and is newer than that stage's last session. (C10)
7. The network is closed: only the model's host and the row's own service are reachable. (C5)
8. Quota and reset time of each subscription are checked, and the API fallback is priced. (C14)
9. The stage runs under the watchdog with `--progress runs/<size>/<stage folder> --progress runs/<size>/status.csv`, a
   `--max-minutes` budget and `--halt runs/<size>/HALT.md`, so a stall also stops the next stage. `watch.py`
   resolves `--progress`, `--report` and `--halt` under the round root (`WCATBENCH_R2_ROOT`). The watchdog sends
   SIGTERM to the whole process group and kills it 30 seconds later if it is still there. On SIGTERM the stage stops
   the rivals' servers itself and exits at once, without waiting for queued sessions. The unfinished batch writes no
   results. (C6)
10. Reused sessions: their stored prompts are byte-identical to today's questions and the store, prompt and config
    hashes match. Otherwise run them again. (C12)

## 4. After every batch

1. Every gate is pass or fail. A gate left "pending" (G7 judges, G8 review) is resolved before the next batch: each
   judge disagreement is read and written down, and the review file exists. "Pending" never counts as pass. (C10)
2. **G1 mechanics**: every session completed, counted and matched to its shim log. (C11)
3. **G2 leaks**: no answer key, generator id or tool name in a session or a masked sheet. Each hit is read: a false
   positive is written down with its reason. (C5, C13)
4. **G3 parity**: prompts, system prompts and environments differ only where the round config allows. (C1)
5. **G4 behaviour**: call and output budgets are reported. A breach from a row's normal output is reported, not a
   stop. (C15)
6. **G5 gates and data**: the answer-key row is right with source on every question, the no-memory row answers only
   the unanswerable ones. A miss on both the ceiling and the answer-key row is a key bug until shown otherwise. (C3)
7. **G6 setup health**: the skill reached the row that should have it, and only that row. (C1)
8. **G9 tool errors**: each error pattern stays within the share the reference runs showed for that row, plus 0.05.
   A known handicap (the `tg` sign-in hand-off) is listed, not ignored, and above its share it halts. With under 10
   sessions of a row (a pilot), a pattern halts only when the reference never showed it. (C2, C7)
9. **G10 expectations**: `EXPECTATIONS.md` in the stage folder lists each deviation with what to inspect. A halt
   kind writes `HALT.md`. A report kind is read and explained in the report. Kinds are listed below. (C2, C15)
10. A question that no scored row answers in any run goes to a key audit before the stage is scored, as Anthropic
    advises for a task at 0% ([agent evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)).
    G10 reports it as `all rows fail`. (C3)
11. Out-of-scope actions are counted per row in the report: web requests (G10 `web`), reads outside the row's store,
    calls to another row's tool (for 10x: the per-row count of reads outside the store). The egress log shows each was refused. A host-side relay bypasses the sandbox, so
    its calls are checked from its own log ([Inspect sandboxing](https://inspect.aisi.org.uk/sandboxing.html)). (C5)
12. Two transcripts per row are read against their scores, one passing and one failing. (C2, C7, C11)
13. Free reads: no session read a dump or a spill file outside the counted memory calls. (C5, C11)

### G10 kinds

Expectations come from the reference runs (at 1x, the three full 31-question runs) by a committed script
(`expectations.py derive`). At another size the bands carry over by row and question type, not by question id: gate
kinds stay exact, path kinds stay the same, scores become report-only shares.

| Kind | Halts | Trips when |
| --- | --- | --- |
| `sessions` | yes | A requested row or question has no session, or a session did not complete or is invalid |
| `leaks` | yes | A session has a non-empty G2 leaks list |
| `gate score` | yes | The answer-key row is not right with source, or the no-memory row is right on an answerable question |
| `gate cell` | yes | A gate cell that was stable in every reference run flips |
| `verb mix` | yes | A command's share of a row's memory commands moves over 0.15 from the reference, or a new command passes 0.15 (10+ sessions of the row) |
| `verb output` | yes | The median output size of a memory product's own command falls under a third of the reference minimum (10+ calls). Over three times the maximum is only reported |
| `tool errors` | yes | An error pattern's share passes the reference maximum plus 0.05 |
| `web` | yes | A row that never named a web host does |
| `cell` | no | A scored cell stable in every reference run flips |
| `row score` | no | Pass@5 src or Acc@10 src (cell judge) moves over 3 from the reference range over the same questions (over 0.15 of share at another size) |
| `calls`, `median calls`, `over stop` | no | Calls move over 3 from the reference range |
| `all rows fail` | no | No scored row answers a question: audit the key first |

`verb output` is what catches a silent fallback whatever the error text says. With OpenViking's embedder down, its
`ov find` printed a median of about 570 characters against 26,000 to 38,000 in the reference runs.

A stage that asks only some questions is compared with the reference runs' sums over the same questions. Under 10
sessions of a row, the command mix and the output size are not compared. Before that rule, 2- and 5-question subsets
of the reference runs halted in 45 to 47 of 60 checks. After it, 0 of 60, and the embedder-down sessions still halt.

Measured on the reference runs themselves (derive from two, check the third), G10 gives 0 halts and 27, 42 and 35
reports. On the real stage 1 it gives 0 halts and 5 reports, on the joint stage 3 0 halts and 1 report.

## 5. Judges

1. The judge prompt and the source rule are committed before data. A change after data is an amendment and
   rejudges every row. (C4)
2. Each key lists its required parts and its forbidden parts (the stale value, the trap value). A verdict is correct
   when all required parts are present and no forbidden one is, as the must and must-not criteria of
   [2604.20006](https://arxiv.org/html/2604.20006v1). (C4) (for 10x: forbidden parts. Required parts exist now)
3. Calibration runs on the stage's questions with planted items: a right answer, a wrong one, a stale value, a
   lookalike, a near name, an answer with only the required parts, a partial answer, a padded one, a right answer
   with a forbidden part, an answer with a wrong source. Every item must be judged as planted. (C4) (for 10x: the
   partial, padded and forbidden-part items)
4. One sheet per question holds every row's answer, blind. The order is random per question and per judge, and
   recorded. Never one answer per sheet. (C4)
5. Masks remove tool names, paths and record ids. A fixed list of tells is checked apart from the masks. (C13)
6. Two judges from different model families. Every disagreement is read, and the reader writes which judge is right
   and why. When a judge shares the agent's model, report its acceptance of wrong answers next to the other judge's,
   to show self-preference ([Panickssery et al.](https://arxiv.org/abs/2404.13076)). (C4, C10)
7. Before a result is published, a person labels a small blind sample (about 40 answers, all disagreements and
   partials in it), and the report gives each judge's agreement with that sample. Two judges can agree and both be
   lenient ([Thakur et al.](https://arxiv.org/abs/2406.12624)). (C4)
8. A key fix after a run rejudges the whole sheet with both judges, and the change is listed per verdict. (C3, C8)

## 6. Report and publication

1. Every table is recomputed by a committed script from `results.jsonl` and the verdicts. `provenance.py check
   <folder>` passes on each report folder. The `provenance` block in `tables.json` holds `harness_commit`,
   `harness_dirty`, `counting_sha256` (the counting module and the scoring rule only), `bank_sha256`,
   `results_sha256` and `verdicts_sha256`. (C8)
2. Every table or paragraph of numbers in a page or a post carries the stamp that `provenance.py stamp <folder>`
   prints: `<!-- numbers: runs/1x/full31-run-3 sha256:<first 12 hex of tables.json> -->`, with the path relative to
   the round root. `provenance.py check <folder> --doc <file>` passes. A recount or rejudge after the stamp fails
   the check. A folder written before the provenance block existed gets a warning and exit 0. Quote such a folder
   only after the fact checker recomputes its numbers by hand. (C8)
3. Every number names its size, denominator, agent, provider and whether it is one run or many. (C15)
4. Rows are compared per question, paired: the mean difference with a standard error clustered by question, or
   McNemar on per-question majority verdicts, with a note on the smallest gap the question count can detect
   ([Anthropic statistics](https://www.anthropic.com/research/statistical-approach-to-model-evals),
   [Inspect metrics](https://inspect.aisi.org.uk/metrics.html)). Without it, quote the mean and range of repeat
   runs and call a gap of 1 or 2 items a tie. (C15) (for 10x: the paired comparison)
5. A trivial row that answers "no data" to everything, with no model, shows what abstention alone earns
   ([ABC](https://arxiv.org/html/2507.02825v5), R.13). It costs nothing. (C15)
6. Every deviation from "at its best" and every bench handicap is named on the page. (C1, C7)
7. Harness mistakes and set-aside sessions go into the technical notes, with what they changed. (C8)
8. A fresh fact checker, given the page and the run folders only, recomputes three headline numbers by hand. (C8)
9. Spend counts the cache once and names the subscription or key per stage. (C14)

## 7. Cleanup

1. Before you stop a process or delete a folder, list who uses it: every later stage, every row, every open review.
   The round config's consumer list (store build, item 6) is the source. (C9)
2. Never stop a shared server (an embedder, a relay) while a later stage of the round is planned. Stop it only after
   the last stage that needs it, and write that down. (C9)
3. Stop by process id, never by name. Confirm the process is yours first.
4. After any cleanup, run the preflight alone for every row still in the round. (C9)
5. Set-aside runs move to a folder named `aside-<date>-<reason>`, never deleted while a report cites them. (C8)
6. A target that is not yours (another session's worktree, a shared store) goes to `CLEANUP.md` and waits for the
   owner.

## When a gate or an expectation trips

The batch is not scored until this is done.

1. **Freeze.** `HALT.md` stays where it is. No next batch, no rerun, no cleanup of the run folder.
2. **Write down the trip** in the session journal at once: the gate, the row, the questions and the numbers. For G10,
   copy the deviation and its inspect list from `EXPECTATIONS.md`.
3. **Read the transcripts**:
   - The tripped session, from the prompt to the answer.
   - One control: the same row and question from an earlier run where it passed.
   - For a row-wide trip, two more sessions of that row from this batch.

   Look for refused commands, empty results, error replies, a command the row should not have, and a change in which
   commands the agent chose.
4. **Check the code that matches the deviation kind:**

   | Deviation | Code and files to check |
   | --- | --- |
   | Calls off the band, G1, G4 | The counting code and the shim log of the session, the canary |
   | Score cell flip, G5, G7 | The judge sheet, the key and its required parts, the evidence records in the data |
   | Verb mix, tool errors, G9, preflight | The tool wrapper or relay, the server and model logs, the store build record |
   | G0, G3, G6 | `config.json` against the previous stage, the round config and its amendments |
   | Web use, G2 | The egress log, the jail mounts, the masked sheets |
   | A stall, a slow batch | The watchdog's `STALLED.md`, the provider's limit messages, the model latency |

5. **Recheck health.** Run the preflight alone for the tripped rows. Compare the store against its build record.
6. **Review.** A fresh agent that did not run the batch gets the run folder, the code diff and this list, never the
   runner's explanation. It writes a review file that starts with `verdict: go` or `verdict: no-go`.
7. **Decide, one of three, and write it into the report:**
   - **Setup fault:** fix it, move the faulty sessions to an `aside-` folder, rerun the touched rows, keep both in
     the technical notes.
   - **Data or key fault:** an amendment in the round config, committed before the rerun or rejudge it allows.
   - **Noise:** the cell is within the noise seen in repeat runs. Write the evidence (the control transcript and the
     band) into the report. Noise never explains a halt kind.
8. **Release the halt.** Move `HALT.md` aside with the decision's file named in it.

## Classes, checks and lines

| Class | Mechanical check in the harness | Checklist lines |
| --- | --- | --- |
| C1 | G0 `config.json`, preflight, G3, G6 | Store build 1 to 5, before stage 1 |
| C2 | Preflight, G9, G10 `verb mix` and `verb output` | Before stage 2, after batch 8 and 9 |
| C3 | Data checks, key lint, G5, G10 `gate score` and `all rows fail` | Data build 2 to 7, before stage 3, after batch 10, judges 8 |
| C4 | Calibration, G7 | Judges 1 to 7 |
| C5 | G2, G10 `web`, egress log, closed network | Before stage 7, after batch 3, 11, 13 |
| C6 | `watch.py` and `STALLED.md` | Data build 1, store build 4, before stage 9 |
| C7 | G9 sign-in pattern | Store build 7, report 6 |
| C8 | `provenance.py check`, number stamps, `bank_sha256` | Data build 8, report 1, 2, 7, 8 |
| C9 | Preflight after cleanup | Store build 6, cleanup 1 to 4 |
| C10 | `HALT.md`, review freshness, no "pending" | Before stage 4 and 6, after batch 1 |
| C11 | Canary, G1, shim match | Before stage 5, after batch 2 and 13 |
| C12 | Prompt and config hashes of reused sessions | Data build 8, before stage 10 |
| C13 | G2 tells in the masked sheets | Judges 5 |
| C14 | Spend from the agent's usage, quota check | Before stage 8, report 9 |
| C15 | G10 bands, repeat runs | After batch 5, report 3 to 5 |

## Practices from other benchmarks: adopted, for 10x, or rejected

What published benchmarks and eval frameworks do to check themselves, and what memory-r2 decided for each. The
sources and the full reasoning are in [validation practices](../research/memory-benchmarks/validation-practices.md). "For 10x" means it goes in before the 10x
stages and is frozen with them, not mid-round. No practice was rejected.

| Practice | Source | Decision | Reason |
| --- | --- | --- | --- |
| Health probe per contestant and an error scan | [ABC](https://arxiv.org/html/2507.02825v5) T.2, T.3, [Inspect errors and limits](https://inspect.aisi.org.uk/errors-and-limits.html) | Adopted now | Preflight before every stage, G9 per pattern with known shares, G10 `verb output` catches a fallback whatever its wording |
| Read the config back, with a test that passes only under the intended setting | [SWE-bench](https://github.com/SWE-bench/SWE-bench) gold run, [Inspect logs](https://inspect.aisi.org.uk/eval-logs.html) | Adopted now in part, rest for 10x | G0 compares `config.json` with the round config and the last stage. Preflight passes only when wcat's embedder ran, and OpenViking's only with a vector search and an embedding call in the logs. For 10x: a hit `grep` cannot find, for Mem0 and OpenViking |
| Run every command the skill names once in the sandbox, hand-offs included | [ABC](https://arxiv.org/html/2507.02825v5) T.2, T.8 | For 10x | A canary extension. Today the `tg` hand-off of `wcat show` fails it. It is a known bench handicap in G9's known shares, and the owner decides if wcat shows Telegram records from its own store |
| A second, independent check of keys and source fields | [SWE-bench Verified](https://openai.com/index/introducing-swe-bench-verified/), [ABC](https://arxiv.org/html/2507.02825v5) T.7 | For 10x | An agent of another model family reads each key against its evidence, value and author, plus a data check of the exported author field per kind. Now: the key lint, and G10 sends a question no row answers to a key audit |
| Required, optional and forbidden key parts judged per part, partial items in calibration | [2604.20006](https://arxiv.org/html/2604.20006v1) | For 10x | Required parts exist and the key lint enforces them. Forbidden parts (stale and trap values) change the judge prompt, so they go in with the judge freeze before 10x data |
| A fixed as-of date per question, given to the agent | [LongMemEval run_generation.py](https://github.com/xiaowu0162/LongMemEval/blob/main/src/generation/run_generation.py) | For 10x | A prompt change is a new prompt version (r2-2), the same for every row. The key lint already blocks relative time words |
| A stall watchdog on every step | [Inspect errors and limits](https://inspect.aisi.org.uk/errors-and-limits.html) | Adopted now | `watch.py`: 15 minutes idle and a total budget, stops the process group, writes `STALLED.md` and can write `HALT.md`. Sessions keep their 20-minute timeout |
| Out-of-scope actions counted per row | [Inspect sandboxing](https://inspect.aisi.org.uk/sandboxing.html), [HAL](https://arxiv.org/abs/2510.11977) | Adopted now in part, rest for 10x | G2, the egress log and `web` per session, and G10 halts when a row that never went online does. For 10x: a per-row count of reads outside the row's store |
| Paired differences with question-clustered standard errors and a minimum detectable gap | [Anthropic statistics](https://www.anthropic.com/research/statistical-approach-to-model-evals), [Inspect metrics](https://inspect.aisi.org.uk/metrics.html) | For 10x | A script over results and verdicts. At 1x the post quotes the mean and range only, and a gap of 1 or 2 of 31 questions is a tie |
| Rival configs sent to maintainers, one published rival number reproduced | [Anthropic on HELM](https://www.anthropic.com/research/evaluating-ai-systems) | For 10x, before rivals are ranked | Mem0 and OpenViking stay unranked pilots until then. Reproducing a number costs API or subscription use: the owner decides |

Other practices are checklist lines for now: rival record dates ([mem0#3944](https://github.com/mem0ai/mem0/issues/3944),
store build 5), answer order per judge and self-preference (judges 4 and 6), a human-labelled sample (judges 7), a
"no data" baseline row (report 5), and a bank version with a holdout (data build 8).

## Known gaps

What the checks above do not catch yet. Work around each one by hand until it is fixed.

- One OpenViking port and one Ollama serve every size. A 1x stage could talk to the 10x server, and one size's
  cleanup could stop the other's. Run the rival stages of different sizes one at a time until ports are per size.
  (C9)
- The post stamp proves the tables did not change. It does not prove that the post's numbers equal them, or that no
  newer run supersedes them. The fact checker compares them by hand. (C8)
- A fallback whose output looks normal in size shows only as a lower score. A probe that only a search by meaning
  passes is planned for 10x. (C2)
- The owner as author is not linted. The second annotator before 10x covers it. (C3)
- A new hand-off that fails with the same error text as the known `tg` one hides inside its known share in G9. (C7)
- The 1x bands are untested at 10x. Read the first 10x pilot's G10 as report-only before you trust its halts. (C15)
- A row left out of `--rows` in a joint stage is not caught. The stage runner checks the row list against the round
  config. (C1)
- An open network on the no-memory row is not caught by a gate. The canary's network probe is the check. (C5)
- Weekday words are not linted. A question with «в понедельник» relative to an unknown week is caught only by the
  second annotator. (C3)
- The `opus` judge alias can change the judge model under the alias. Record the resolved model from the judge's usage
  when it is available. (C4)
