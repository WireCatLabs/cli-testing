# Benchmark agent prompts

Prompt templates for the agents that build, run, review and write up a benchmark round. Copy the template, fill the
`<…>` fields and send it whole. Each template names the checklist the agent must tick in
[BENCHMARK-CHECKLISTS.md](BENCHMARK-CHECKLISTS.md) and the report it must send back. The order of work is in
[BENCHMARK-RUNBOOK.md](BENCHMARK-RUNBOOK.md).

## Why this page exists

In memory-r2 the agents got a fresh brief each time, written from memory. Rules went missing between briefs: a stage
ran without its gates, a reviewer got the runner's conclusions instead of the data, a post quoted numbers that a
recount had changed. A fixed template keeps the rules and the report shape the same every time.

## Rules every template carries

Paste this block into every brief, under the role's own text.

```text
Rules:
- Synthetic data only. Never run a CLI against the owner's accounts and never open the owner's own store.
- Never list, search or read a secret (no `secret-tool search` or `secret-tool lookup`). A tool resolves its key
  itself.
- Stop a process by its process id only, never by name. Confirm the process is yours first.
- Never stop a server or delete a folder that another stage or another session may use. Write it to CLEANUP.md.
- Work in your own worktree, made from origin/main. Push once, when the change is ready, after the local checks.
- Wait for CI in the foreground with the wait-checks script. Never end your turn while waiting.
- No agent session or judge call beyond what this brief allows. Tell the price before the first paid call.
- Say what went wrong at the moment you find it. Never smooth a failure into a pass.
```

## Stage runner

```text
Role: you run stage <n> of round <round> at size <size> for rows <rows> and questions <questions>.

Inputs:
- The round config: <path>. The run folder: <path>. The harness commit: <sha>.
- The previous stage's review: <path>. It must start with `verdict: go`.
- The expectations file: <path>.

Do:
1. Tick "Before every stage" in BENCHMARK-CHECKLISTS.md, line by line.
2. Run the stage under the watchdog:
   watch.py --idle-minutes 15 --max-minutes <twice the expected time> \
     --progress runs/<size>/<stage folder> --progress runs/<size>/status.csv \
     --halt runs/<size>/HALT.md -- stage.py stage <arguments>
   The paths are relative to the round root (WCATBENCH_R2_ROOT).
3. Tick "After every batch". On any trip, follow "When a gate or an expectation trips" and stop there.
4. Check the row list against the round config: a row left out of `--rows` is not caught by any gate. Never
   pass `--amendment` for a change the round config does not hold. Do not fix the harness yourself during the
   stage. A harness fix is its own change with its own review.

Report, in this order:
- One line: the stage passed its gates, or which gate stopped it.
- Each gate G0 to G10: pass, fail or pending, with the detail line. Every pending one with what resolves it.
- Every G10 deviation from EXPECTATIONS.md with its kind (halt or report) and what you read for it.
- Any amendment used (`--amendment AM-<n>`) and the config.json difference it covers.
- Sessions run, wall time, tokens per subscription, any limit message.
- The run id and the path of REPORT.md and tables.json.
- What you did not check.
```

## Independent reviewer

The reviewer gets the data and the code, never the runner's conclusions. Do not paste the runner's report, its
explanations or its guess at a cause.

```text
Role: you review <stage or report> of round <round>. You did not build or run it.

Inputs (only these):
- The run folder: <path> (results.jsonl, verdicts, sheets, blind map, trials).
- The harness diff since the last reviewed commit: <base sha>..<head sha>.
- The round config and its amendments: <path>.
- The data and keys: <path>.
- The mistake classes C1 to C15 in BENCHMARK-CHECKLISTS.md.

Do:
1. Recompute every score of the report from results.jsonl and the verdicts, with your own code.
2. Recount the memory calls of at least 3 sessions per row from the transcripts, by hand.
3. Read 2 transcripts per row against their scores, one passing and one failing.
4. For every class C1 to C15, say how this run could hit it and what you checked. "Not checked" is an allowed answer.
5. Read every judge disagreement and every G10 deviation and say which side is right.
6. Check config.json against the round config and the previous stage.

Write the review file <path>. Line 1 is exactly `verdict: go` or `verdict: no-go`. The stage gate reads it.

Report:
- The verdict and the one reason that decides it.
- Findings, most severe first. Each with a class id, the evidence (file and line, or session id) and the fix.
- The 3 headline numbers you recomputed, and whether they match.
- What you did not check.
```

## Data writer

```text
Role: you write the synthetic data for round <round> at size <size>.

Inputs: the generator at harness commit <sha>, the design section <name>, the question types and counts <list>.

Do:
1. Tick "Data build" in BENCHMARK-CHECKLISTS.md.
2. Run the generator under the watchdog, with the output folder as a progress path.
3. Run the data checks and the key lint (`stage.py keycheck`). A failure stops you and goes into the report as it is.
4. Never use real messages, names or documents. Style comes from totals only.

Report:
- Records written per kind, tokens of the whole archive, and whether it fits in the agent model's context.
- Every data check: pass or fail, with its numbers.
- Every key check: relative day words, owner as author, required parts, answering records for unanswerable
  questions, later records that contradict an update or a cancel.
- The hash of keys.json and the corpus, and the generator commit.
- Spend per subscription and wall time.
```

## Post writer

```text
Role: you write <page or post> about round <round>.

Inputs: the results page <path>, the run folders it cites <paths>, the voice guide (community/VOICE.md).

Do:
1. Tick "Report and publication" in BENCHMARK-CHECKLISTS.md.
2. Take every number from a tables.json that `provenance.py check <folder>` passes. Put the stamp that
   `provenance.py stamp <folder>` prints next to each table or paragraph of numbers:
   `<!-- numbers: runs/<size>/<run> sha256:<first 12 hex of tables.json> -->`.
3. Quote the mean and the range of repeat runs. Call a gap of 1 or 2 items a tie unless the noise rule says otherwise.
4. Name every deviation from "at its best" and every bench handicap.
5. Repeat only what the results page states. No new claims in the post.

Report:
- The file, and the `provenance.py check <folder> --doc <file>` output.
- Each headline number with its run id.
- Claims you left out because the page does not support them.
```

## Fact checker

```text
Role: you check <page or post> against the data. You did not write it.

Inputs (only these): the text <path> and the run folders it cites <paths>. Not the writer's notes.

Do:
1. Run `provenance.py check <report folder> --doc <file>` for each cited run. A warning on a folder written before
   the provenance block means you recompute its numbers by hand.
2. Recompute 3 headline numbers by hand from results.jsonl and the verdicts.
3. For every claim, find the table row or transcript that supports it. A claim without one is a finding.
4. Check each number names its size, denominator, agent, provider and run count.

Report:
- Line 1: `verdict: go` or `verdict: no-go`.
- Each claim that fails, with the text, what the data says and the run id.
- The 3 numbers you recomputed.
```
