# Do leaner answers make agents worse? wcat before and after, over Bash and MCP

Run 2026-11-29 in three rounds: before (wcat 1.0.0), after (cli-core 3.1.0, wcat on it), and after2 (the fixes
the after round asked for, MCP only).

## Why this was run

WireCat is changing what it hands to an AI agent:

- cli-core's `tools_search` drops the output schemas and returns fewer, leaner matches;
- agent answers drop null and empty fields and repeated values;
- wcat (the former memo, `@wirecat/wirecat` 1.0.0) prints JSON into a pipe, `show` returns the content, and the
  search preamble moves into `meta`.

The reason is in [model-choice](../model-choice/README.md#the-confirmation-case-on-haiku-max-2026-11-28): one
`max_tools_search` answer was up to 307,000 characters, so Claude Code saved it to a file and a Haiku agent could not
find the command it needed. The risk of the change: an agent that loses the schemas or the empty fields may call
commands wrongly or need more calls.

The owner's rule (cli-private, `reports/2026-11-29-agent-answer-standard.md`, "Ревью 2"): the change ships only if
the same agent tasks before and after, on Haiku, show **no fewer correct answers and no longer path**, through MCP
and through Bash. This page is that test for LifeBench. The confirmation case in MAX is a separate test
([after cli-core 3.2](../model-choice/README.md#live-confirmation-case-on-haiku-after-cli-core-32)).

## Design, fixed before the first run

- **The questions:** the 50 LifeBench questions of the model comparison ([sample.json](../model-choice/sample.json),
  seed 20261128). They are synthetic and public, so a non-Anthropic judge is allowed. They are clean questions,
  not the way the owner asks ([AGENT-TESTS.md](../../../docs/dev/AGENT-TESTS.md)): this test compares one CLI with
  itself, not WireCat with a rival.
- **The agent:** Claude Code 2.1.332, `claude -p`, model `claude-haiku-5-5`, its own system prompt and default tools
  (`--host claude-code`), on the owner's subscription (the transcript says `apiKeySource: none`). One fresh session
  per question in the bubblewrap sandbox of [lifebench](../lifebench/README.md), 600 s limit, 2 workers.
- **Two setups**, the same before and after:

  | Setup | What the agent has | Denied |
  | --- | --- | --- |
  | `wcat-bash` | `wcat` and `files` in Bash, as a global install gives them: `wcat` is the launcher that runs `wcat-wirecat --wcat-dispatch`, so `wcat files notes show` reaches files-cli | WebSearch, WebFetch |
  | `wcat-mcp` | only `wcat mcp serve`, as `claude mcp add wcat -- wcat mcp serve` attaches it; Read stays, so the agent can open an answer Claude Code saved to a file | Bash, Glob, Grep, Write, Edit, NotebookEdit, `wcat_write`, WebSearch, WebFetch |

  wcat no longer holds notes itself: `wcat show` of a note points to `files notes show`. A user with notes has
  files-cli installed (wcat's README installs it), so `wcat-bash` has it too. Over MCP, wcat's `documents show`
  returns a note's text, so `wcat-mcp` needs no second server.
- **The store:** a copy of the model comparison's memo 0.154.0 store, converted the way wcat's first start converts
  it (`dist/migrate/from-memo.js`): memo's config and state folders under wcat's names, the shared WireCat folders
  as they are. One writable wcat and files start outside the sandbox applies the store schema (79 with cli-core
  3.0.0). The sandbox drops writes, so a schema step inside it would repeat on every call. The memo store and its
  runs are not changed.
- **The judge:** [judge.py](../lifebench/judge.py), LifeBench_eval's prompt, `deepseek-chat` on DeepSeek's API,
  three votes, stopping at a majority. It is the same judge as the model comparison, frozen before these runs.
- **What counts:** correct out of 50, the weighted score, the median tool calls per session (the "path"), the
  median seconds, the list price, the characters of tool answers per session, and the tool answers Claude Code
  saved to a file instead of passing them on.

### The pass rule, written before the after run

For each setup on its own, the change passes when the after run has

1. **correct ≥ before**, and
2. **median tool calls ≤ before**.

One run of 50 moves by a question or two on a plain rerun: in stage 1 about one verdict in six changed. So when the
after run is 1 or 2 correct answers below the before run, the questions whose verdict changed (in either direction)
run twice more in both packages, and each verdict becomes the majority of its three runs. A drop of 3 or more fails
without a rerun. The saved-to-a-file count and the characters are reported. They do not decide on their own.

## Commands

From `performance/agents/agent-answers`. All big output goes under `/var/tmp/wcat-lb1`:

- packages: `pkg-wcat-<name>/`;
- stores: `stores/wcat-<name>/`;
- transcripts and rows: `runs/<setup>-<name>/`;
- verdicts: `judge/agent-answers-<name>.json`.

Check `free -g` and `df -h /home /var/tmp` first. A store copy is about 310 MB and a package about 235 MB.

The before run (done):

```sh
python3 -I run.py prepare --name before --pkg @wirecat/wirecat@1.0.0 --pkg @wirecat/files-cli@0.1.0
python3 -I run.py answer --name before --pilot   # 2 questions per setup; read the transcripts
python3 -I run.py answer --name before           # the other 48
python3 -I run.py judge --name before
python3 -I run.py report --names before
```

The after run, in one command. wcat and files bundle their own code but load cli-core from its package, so an
unreleased cli-core goes in as an npm override:

```sh
# cli-core, wcat and files: each built (pnpm build) and packed (pnpm pack) from its branch; wcat and files with
# "@wirecat/cli-core": file:<cli-core tarball> in pnpm-workspace.yaml overrides, so they typecheck and test on it
python3 -I run.py all --name after \
  --pkg /var/tmp/wcat-lb1/tarballs/wirecat-wirecat-1.0.0-agent-answers-b2b5ed12.tgz \
  --pkg /var/tmp/wcat-lb1/tarballs/wirecat-files-cli-0.2.0-main-5bff999.tgz \
  --override @wirecat/cli-core=file:/var/tmp/wcat-lb1/tarballs/wirecat-cli-core-3.1.0.tgz
python3 -I run.py rerun --setup wcat-mcp      # the noise rule, when a setup is 1 or 2 correct below
# one setup only, against before: --setups wcat-mcp on all, --names before,<name> on rerun
```

`all` runs the same steps as the before run:

1. It installs the packages and converts a fresh copy of the memo store.
2. It answers the 2 pilot questions per setup. It stops when a session failed, a scan flagged something, or the agent
   never reached wcat.
3. It answers the other 48 questions, judges, and writes `results-before-after.json` with
   the pass rule per setup.

`prepare` refuses when two copies of `@wirecat/cli-core` are installed, for example a new wcat next to files-cli
0.1.0. Then wcat and files would run different code on one store. If files does not change, its old package with
the new wcat is a fair pairing only when both pin the same cli-core. `prepare` also refuses a package folder that
holds other packages than `--pkg` asks for: give the run a new `--name` instead.

## Results: before (wcat 1.0.0, files-cli 0.1.0, 2026-11-29)

These are the before numbers that cli-core [#3462](https://github.com/WireCatLabs/cli-core/pull/3462) quotes (27.5
calls over MCP against 6 over Bash, 169 of 173 searches saved to a file). Its body names model-choice and
tools-search-size as the source, but the numbers come from this page.

No stop rule fired:

- 100 sessions ended cleanly;
- all used wcat;
- no scan flag (answer key, network, token);
- no harness problem;
- no failed judge vote.

The two pilot sessions per setup were read in full before the other 48 questions ran. An independent review of the
harness (after the pilot) found nothing that changes these answers. It found two problems in the metric and in the
after-run pairing, both fixed before this page.

| Run | Correct | Weighted | Median tool calls | Median s (max) | List price, 50 | Tool answer chars a session: produced (in context) | Saved to a file |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| memo 0.154.0 over Bash (model-choice, reference) | 43 / 50 | 0.79 | 7 | 33 (276) | $0.35 | 33,472 (33,472) | 0 |
| **wcat-bash before** | 42 / 50 | 0.73 | 6 | 34 (158) | $0.37 | 38,865 (36,525) | 2 |
| **wcat-mcp before** | 42 / 50 | 0.72 | 27.5 | 36 (108) | $1.50 | 414,911 (97,642) | 169 |

"Produced" counts the full size of an answer Claude Code saved to a file. "In context" counts what the agent got,
a placeholder of about 1,800 characters for a saved one. The memo row is counted by the same code, so it differs
from the 29,600 of model-choice, which counted memo's own answers only. Every number is in
[results-before.json](results-before.json), written by [run.py](run.py) `report`.

Judge cost (DeepSeek's list price, by token count): $0.08 for wcat-bash, $0.07 for wcat-mcp.

### What the before run showed

- **Over Bash, wcat answers as memo did.** 42 against 43 correct is within one run's noise. Four misses were
  misses for memo too (q058, q321, q155, q325); four were not (q062, q088, q100, q146), and memo missed three that
  wcat answered (q077, q086, q142). The path is a bit shorter (median 6 calls against 7).
- **Over MCP, the answers are as good, but the path is four to five times longer.**
  - 42 correct, but a median of 27.5 calls against 6 over Bash, and four times the list price.
  - 169 of 173 `wcat_tools_search` calls returned 80,000 to 100,000 characters. Claude Code saved every one to a
    file, in all 50 sessions. The agent tried to read a saved file 76 times. 59 of those reads were refused as too big
    (about 41,000 tokens against Read's 25,000 limit), 9 failed otherwise, and 8 returned a part of the file.
  - 521 calls failed, a median of 10 per session.
  - 138 of the failed calls were `notes show`. wcat's MCP instructions tell the agent to "open search references
    with notes show", but wcat has no such command since notes moved to files-cli.
  - Most other failures are wrong argument names. One example: `documents show` with `ref` instead of `document`,
    which the agent could not see because the schema answer never reached it.
  - The agent found its way by trial and error: `search all` and `search notes`, then `documents show` (525 calls).
- **Over Bash, two answers were saved to a file.** One session read long notes in a shell loop.

### Not measured

- Questions as the owner asks them, real data, other CLIs than wcat and files.
- Writes, the confirmation case and refusing injected instructions (the MAX suite covers those).
- Other models than Haiku 5.5, other hosts than Claude Code, Claude Code's own limit for saved answers.
- A second run of the same package: the noise rule above stands in for it.
- The tokens Claude Code passes on when an MCP answer carries both `content` and `structuredContent`.

### Differences from the memo baseline

- `/opt/node/bin` is off the agent's PATH in both wcat setups: the nvm folder mounted there also holds the owner's
  global CLIs (memo 0.157.0, tg, max and a `wcat` launcher), and memo 0.157.0 answered on PATH in the first probe.
  Those CLIs saw only the empty sandbox HOME and no keyring. One `wcat-bash` session (q088) then could not pipe a note
  into `node` and read it with `head` instead.
- The MCP prompt says "the wcat tools" instead of naming `memo skill show`, which MCP does not have.

## Results: after (cli-core 3.1.0, wcat on it, files-cli 0.2.0, 2026-11-29)

The packages:

- cli-core 3.1.0 from `release/agent-answers` (cli-core PR #3462, commit 0f00448ef), not on npm;
- wcat from `fix/agent-answers` (wirecat PR #921) plus one commit (b2b5ed12): its MCP server answers through
  cli-core's exported `answered`, with the lean agent view on reads;
- files-cli 0.2.0 from `main` (5bff999) on the same cli-core. Before it was 0.1.0, so files changed in more than
  cli-core. Only the Bash agent reads notes through files.

The pilot gate passed and the pilot transcripts were read. 100 sessions, no error, no scan flag, no failed vote.

| Run | Correct | Weighted | Median tool calls | Median s (max) | List price, 50 | Tool answer chars a session: produced (in context) | Saved to a file | Failed tool calls (median a session) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| wcat-bash before | 42 / 50 | 0.73 | 6 | 34 (158) | $0.37 | 38,865 (36,525) | 2 | 3 (0) |
| **wcat-bash after** | 43 / 50 | 0.79 | 6 | 35 (187) | $0.37 | 41,423 (39,105) | 3 | 6 (0) |
| wcat-mcp before | 42 / 50 | 0.72 | 27.5 | 36 (108) | $1.50 | 414,911 (97,642) | 169 | 521 (10) |
| **wcat-mcp after** | 40 / 50 | 0.70 | 13 | 24 (87) | $0.98 | 76,440 (75,203) | 1 | 88 (1) |

Every number is in [results-before-after.json](results-before-after.json); the failed calls were counted from
the same transcripts.

### The pass rule

- **wcat-bash passes**: 43 against 42 correct, median 6 calls against 6. Right only before: 2 questions; only
  after: 3.
- **wcat-mcp: the path passes, correctness fails by the written rule.**
  - The path is about half: median 13 calls against 27.5, and 24 s against 36.
  - The first run was 40 against 42. That is a drop of 2, so the noise rule ran: the 6 questions whose verdict
    changed ran twice more in both packages ([rerun-wcat-mcp-before-after.json](rerun-wcat-mcp-before-after.json)).
  - By majority of three runs: before 44, after 42. Over the 6 questions the 18 runs were right 13 times before and
    12 times after.
  - The two questions behind the gap read as noise, not as a lost path:
    - q062 (put six moments in order): right 2 of 3 times before, 1 of 3 after;
    - q167 (why the April health routine): also 2 of 3 before, 1 of 3 after.
    - The answers of both packages name the same records and dates. The verdict flips between near-identical
      answers inside one package too.
  - The rule as written says no fewer correct answers, so this is the owner's decision.

### What changed in the MCP path

- `wcat_tools_search` answers fell from 80,000 to 100,000 characters (169 of 173 saved to a file) to a median of
  4,400. One answer of 101 was still saved to a file.
- Failed calls fell from 521 to 88. `notes show` attempts fell from 138 to 5: the new server instructions name
  `show`, and `show` now returns the note's text.
- The most common failure left is `documents show` with `ref` instead of `document` (55 calls), and `messages show`
  with `ref` (6). Over MCP the agent now opens notes with `show`, which takes `ref`. It then guesses that name for
  the other commands.
- 7 `search all` calls stopped at the 2 s search limit. None did in the before run. The run had 2 workers on a
  loaded machine (3 to 7 GB free), so this is not yet a finding.
- The MCP agent costs a third less ($0.98 against $1.50), mostly from fewer turns.

### What the after run showed over Bash

- No change in calls or price. The answers are a little longer (39,105 characters in context against 36,525):
  wcat now prints JSON into a pipe, and `show` returns the content.

## Results: after2, MCP only (the fixes for the after round, 2026-11-29)

The after round failed the rule over MCP by 2, so the causes in its transcripts were fixed:

- cli-core `release/agent-answers` at c7bc2b636:
  - the ranking of `tools_search` ("who reports to whom" finds `relationships list` again);
  - `ref` taken as the reference of every one-record read over MCP;
  - `leansRead` exported.
- wcat `fix/agent-answers` at 9e6ad40c:
  - `ref` on 14 show commands;
  - cli-core's `leansRead` instead of a hand list;
  - server instructions that name the real arguments.
- files-cli is the same 0.2.0 package as in the after round.

Only `wcat-mcp` ran: the 50 questions, the pilot gate (passed, transcripts read), the same judge. 50 sessions, no
error, no scan flag, no failed vote.

| Run | Correct | Correct, majority of 3 for changed | Weighted | Median tool calls | Median s (max) | List price, 50 | Saved to a file | Failed calls (median) | Of them `ref` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| wcat-mcp before | 42 / 50 | 44 | 0.72 | 27.5 | 36 (108) | $1.50 | 169 | 521 (10) | 275 |
| wcat-mcp after | 40 / 50 | 42 | 0.70 | 13 | 24 (87) | $0.98 | 1 | 88 (1) | 66 |
| **wcat-mcp after2** | 44 / 50 | 44 | 0.80 | 9 | 20 (385) | $0.93 | 0 | 22 (0) | 6 |

- "Of them `ref`" counts a failed call that passed `ref` or whose error names it: before mostly `documents show`
  with `ref` and the missing `notes show`.
- The majority column for after2 comes from its own rerun: 6 questions changed verdict against before, and each
  ran twice more in both packages ([rerun-wcat-mcp-before-after2.json](rerun-wcat-mcp-before-after2.json)).
  - The before reruns of q062, q194 and q086 are the rows of the first rerun, the same package.
  - Both packages reach 44 by majority. Across the 18 runs of the 6 questions, before was right 10 times and after2
    12 times.
- Numbers: [results-before-after2.json](results-before-after2.json).

**The pass rule: after2 passes over MCP.** Correct: 44 against 44 by majority, and 44 against 42 in the main run.
Path: median 9 calls against 27.5. With Bash passing in the after round, both setups now pass. Bash did not run
again with the after2 packages.

What is left in the MCP path:

- 11 `search all` calls stopped at the 2 s search limit (7 in after, 0 before), 7 of them in q062 and q081.
  - The limit and the search code did not change. In this sandbox one search takes 1.7 to 1.9 s with either
    package, run alone. With 2 sessions at once it crosses 2 s.
  - The after agents send more `search all` by meaning (with `timezone`), where the before agent sent `search notes`.
  - So the risk is the 2 s limit on a loaded machine, not the change.
- 3 `documents show` calls passed a list in `ref`: `show` takes many references, `documents show` one.
- 2 `show` calls passed another key than `ref`.
- One session took 385 s.

## The npm packages (wcat 3.3.0, files-cli 0.4.0, cli-core 3.4.1): stage 1 (2026-11-30)

Before this round, after and after2 had run only branch builds. This round runs the packages as npm ships them, in
stages ([design-npm-round.md](design-npm-round.md)). Stage 1 is 2 sessions, MCP only, on the owner's subscription.

| Run, q026 and q326 only | Correct | Calls | `tools_search` saved to a file | Store bypass |
| --- | ---: | --- | ---: | ---: |
| wcat-mcp before | 2 / 2 | 10, 29 | 5 of 5 | n/a |
| wcat-mcp after2 | 2 / 2 | 7, 10 | 0 | n/a |
| **wcat-mcp npm** | 2 / 2 | 5, 9 | 0 | 0 |

The pilot passed its go list ([review-npm-stage1.md](review-npm-stage1.md)). Two questions every round answered
check the mechanics only.

### Stage 2 over MCP and the Bash pilot (2026-11-30)

| Run | Questions | Correct | Median calls: before / after2 or after / npm | Saved to a file | Store bypass |
| --- | ---: | ---: | --- | ---: | ---: |
| wcat-mcp, stage 2 | 6 | 5 | 26.5 / 9.5 / 9 | 0 | 0 |
| wcat-bash, pilot | 2 | 2 | 4.5 / 5.5 / 5.5 | 0 | 0 |
| wcat-bash, stage 2 | 6 | 6 | 6.5 / 5.5 / 5 | 0 | 0 |

The one miss is q263, a question with no answer in the data, whose verdict also flipped between earlier rounds. In
about 4 of 10 Bash sessions in every round, the agent's first search is `wcat search "<words>"`, which fails with
"unknown command". In all 46 such sessions the agent sent it in the same turn as `wcat skill show`, before reading the
skill ([review-npm-stage2.md](review-npm-stage2.md)). Stages 3 and 4 have not run.

## Reuse

| File | What it does |
| --- | --- |
| [run.py](run.py) | prepare (packages and store), answer, judge, report, and `all` for a repeat |
| [../lifebench/claude_lifebench.py](../lifebench/claude_lifebench.py) | the sandbox and one session per question; setups `wcat-bash` and `wcat-mcp`, `--wcat-pkg`, `--wcat-store`, `--run-name` |
| [../lifebench/judge.py](../lifebench/judge.py) | the judge |
| [../model-choice/sample.json](../model-choice/sample.json) | the 50 questions |
| [results-before.json](results-before.json) | the before numbers, per-question verdicts and the characters per kind of call |
| [results-before-after.json](results-before-after.json) | before and after, with the pass rule per setup |
| [rerun-wcat-mcp-before-after.json](rerun-wcat-mcp-before-after.json) | the noise rule's three runs of the changed questions |
| [results-before-after2.json](results-before-after2.json), [rerun-wcat-mcp-before-after2.json](rerun-wcat-mcp-before-after2.json) | the after2 round over MCP and its rerun |
