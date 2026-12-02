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

Each class has an id (C1 to C15). The table at the end gives the mechanical check and the checklist line for each.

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
   loops or hangs stops and writes `STALLED.md`. (C6)
2. The data checks run as code and pass. A failing check stops the build and goes to the owner. (C3)
3. Every key is checked against the data: no relative day word («сегодня», «вчера», «на прошлой неделе») unless the
   session clock is set to the key's day for every row, the owner is never the author where the question asks who
   wrote it, and every multi-part answer names its required parts. (C3)
4. Every "unanswerable" question is checked for a record that answers it, and every "update" or "cancel" key for a
   later record that contradicts it. Search the whole archive for the key's values and their word forms, not only
   the evidence records. (C3)
5. A second agent, which did not write the data, reads a blind sample of keys against their evidence and signs a
   review file. (C3)
6. The data is frozen with a hash (`keys.json`, the corpus) before any paid stage. A later change is a new data
   version and reruns the stages it touches. (C12)
7. Real data never goes in. Style numbers from the owner's archive are totals only.

## 2. Store build, per contestant

1. Write the "at its best" configuration into the round config before the build: version (pinned install, never
   `PATH`), default model of that version, documented retrieval, native ingestion, language settings, extraction
   on or off. Cite the product's own docs or code for each value, with the date read. (C1)
2. A deviation from "at its best" is named in the round config with its reason, and the row is labelled (for example
   "unranked pilot, not at its best"). (C1)
3. The build runs under the watchdog. A paid build also has its cost estimate told to the owner first. (C6, C14)
4. Verify the effective configuration after the build, from the running system, not from the config file:
   - The version the binary prints.
   - The embedding model the store used, read from the store or the server log.
   - Extraction or summary settings, read back (Mem0 `infer`, OpenViking summary language on a sample of
     summaries).
   - The record count in the store against the dataset.

   Save the output as the build's evidence next to the store. (C1)
5. Every model server a store needs (an embedder, a reranker) is listed in the round config as a consumer of that
   store, with how the harness starts it. (C9)
6. Compare what each contestant can do with what a real install can do: signed-in hand-offs, default skills, the
   commands the skill names. A missing piece is fixed in the bench or named as a handicap on the results page. (C7)

## 3. Before every stage

1. Gate **G0 configuration** passes: `config.json` in the stage folder matches the round config and the previous
   stage's `config.json`. A difference needs an amendment in the round config, written before the stage. (C1)
2. The **preflight** passes: each row's own search finds a known record through the session's real path (jail, shim,
   relay), the store holds what its build recorded, and no fallback answered. (C1, C2, C9)
3. No `HALT.md` waits in the run folder. (C10)
4. The canary passed for these rows, and the judge calibration passed for these questions. (C11, C4)
5. The previous stage's review file starts with `verdict: go` and is newer than that stage's last session. (C10)
6. The network is closed: only the model's host and the row's own service are reachable. (C5)
7. Quota and reset time of each subscription are checked, and the API fallback is priced. (C14)
8. The stage runs under the watchdog, with the stage folder as a progress path. (C6)
9. Reused sessions: their stored prompts are byte-identical to today's questions and the store, prompt and config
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
8. **G9 tool errors**: error replies under 10% of each row's sessions. Above that, `HALT.md` is written. (C2, C7)
9. **G10 expectations**: the run is within the reference bands. A halt kind writes `HALT.md`. A report kind is listed
   in the report and read. (C2, C15)
10. Web named in commands: every case is read. The egress log shows it was refused. (C5)
11. Two transcripts per row are read against their scores, one passing and one failing. (C2, C7, C11)
12. Free reads: no session read a dump or a spill file outside the counted memory calls. (C5, C11)

## 5. Judges

1. The judge prompt and the source rule are committed before data. A change after data is an amendment and
   rejudges every row. (C4)
2. Calibration runs on the stage's questions with planted items: a right answer, a wrong one, a stale value, a
   lookalike, a near name, an answer with only the required parts, an answer with a wrong source. Every item must
   be judged as planted. (C4)
3. One sheet per question holds every row's answer, blind and in random order. Never one answer per sheet. (C4)
4. Masks remove tool names, paths and record ids. A fixed list of tells is checked apart from the masks. (C13)
5. Two judges from different model families. Every disagreement is read, and the reader writes which judge is right
   and why. (C4, C10)
6. A key fix after a run rejudges the whole sheet with both judges, and the change is listed per verdict. (C3, C8)

## 6. Report and publication

1. Every table is recomputed by a committed script from `results.jsonl` and the verdicts. `provenance.py check`
   passes on each report folder. (C8)
2. Every number in a page or a post carries a stamp `<!-- numbers: <run id> sha256:<first 12> -->` near it, and
   `provenance.py check --doc <file>` passes. A recount or rejudge after the stamp fails the check. (C8)
3. Every number names its size, denominator, agent, provider and whether it is one run or many. A gap of 1 or 2
   items is a tie unless the noise rule says otherwise. Quote the mean and the range of repeat runs. (C15)
4. Every deviation from "at its best" and every bench handicap is named on the page. (C1, C7)
5. Harness mistakes and set-aside sessions go into the technical notes, with what they changed. (C8)
6. A fresh fact checker, given the page and the run folders only, recomputes three headline numbers by hand. (C8)
7. Spend counts the cache once and names the subscription or key per stage. (C14)

## 7. Cleanup

1. Before you stop a process or delete a folder, list who uses it: every later stage, every row, every open review.
   The round config's consumer list (store build, item 5) is the source. (C9)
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
2. **Write down the trip** in the session journal at once: the gate, the row, the questions and the numbers.
3. **Read the transcripts**:
   - The tripped session, from the prompt to the answer.
   - One control: the same row and question from an earlier run where it passed.
   - For a row-wide trip, two more sessions of that row from this batch.

   Look for refused commands, empty results, error replies, a command the row should not have, and a change in which
   commands the agent chose.
4. **Check the code that matches the deviation kind:**

   | Deviation | Code and files to check |
   | --- | --- |
   | Calls or tokens off the band, G1, G4 | The counting code and the shim log of the session, the canary |
   | Score cell flip, G5, G7 | The judge sheet, the key and its required parts, the evidence records in the data |
   | Verb mix, tool errors, G9, preflight | The tool wrapper or relay, the server and model logs, the store build record |
   | G0, G3, G6 | `config.json` against the previous stage, the round config and its amendments |
   | Web use, G2 | The egress log, the jail mounts, the masked sheets |
   | Seconds off the band, a stall | The watchdog's `STALLED.md`, the provider's limit messages, the model latency |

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

| Class | Mechanical check | Checklist lines |
| --- | --- | --- |
| C1 | G0 `config.json`, preflight, G3, G6 | Store build 1 to 4, before stage 1 |
| C2 | Preflight, G9, G10 verb mix | Before stage 2, after batch 8 and 9 |
| C3 | Data checks, G5 | Data build 2 to 5, judges 6 |
| C4 | Calibration, G7 | Judges 1 to 5 |
| C5 | G2, egress log, closed network | Before stage 6, after batch 3, 10, 12 |
| C6 | `watch.py` and `STALLED.md` | Data build 1, store build 3, before stage 8 |
| C7 | G9 sign-in pattern | Store build 6, report 4 |
| C8 | `provenance.py check`, number stamps | Report 1, 2, 5, 6 |
| C9 | Preflight after cleanup | Store build 5, cleanup 1 to 4 |
| C10 | `HALT.md`, review freshness, no "pending" | Before stage 3 and 5, after batch 1 |
| C11 | Canary, G1, shim match | Before stage 4, after batch 2 and 12 |
| C12 | Prompt and config hashes of reused sessions | Data build 6, before stage 9 |
| C13 | G2 tells in the masked sheets | Judges 4 |
| C14 | Spend from the agent's usage, quota check | Before stage 7, report 7 |
| C15 | G10 bands, repeat runs | After batch 5, report 3 |
