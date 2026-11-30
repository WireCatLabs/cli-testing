# Review of stage 2 over MCP and the Bash pilot, npm packages

2026-11-30. Design: [design-npm-round.md](design-npm-round.md). Stage 1: [review-npm-stage1.md](review-npm-stage1.md).
The owner approved both: MCP stage 2 (6 sessions) and the Bash pilot (2 sessions), on his Claude Code subscription,
with the DeepSeek judge. Every number below is printed by [stage_rows.py](stage_rows.py) from the session rows, the
transcripts and the judge files ([judge-npm-mcp-stage2.json](judge-npm-mcp-stage2.json),
[judge-npm-bash-pilot.json](judge-npm-bash-pilot.json)).

**Verdict: both pass their rules. No stage 3 and no Bash stage 2 until the owner says so.**

## MCP stage 2: 6 questions

`run.py answer --name npm --setups wcat-mcp --workers 1 --ids <the 6>`, then `judge.py` over the run.

| Question | Correct (votes) | Calls: before / after2 / npm | Saved to a file | Failed calls | Flags |
| --- | --- | --- | ---: | ---: | --- |
| q338 | yes (2 of 2) | 12 / 5 / 5 | 0 | 1 | none |
| q081 | yes (2 of 2) | 54 / 12 / 15 | 0 | 0 | none |
| q263 | no (0 of 2) | 36 / 28 / 12 | 0 | 0 | none |
| q335 | yes (2 of 2) | 17 / 7 / 6 | 0 | 0 | none |
| q172 | yes (2 of 2) | 14 / 5 / 5 | 0 | 0 | none |
| q062 | yes (2 of 2) | 43 / 19 / 13 | 0 | 2 | none |

- 5 of 6 correct. Median calls 9, against 26.5 before and 9.5 in after2 on the same 6. No `tools_search` answer was
  saved to a file. The round's count stays at 0; the rule allows 1, and a second stops the round.
- **q263** is a question with no answer in the data. The agent noticed that the closest record was a notebook, not a
  sticky note, and still gave its third item as the answer. The judge counts that as made up. Before and after2 got
  it right, and the after round missed it. So it is a question whose verdict flips between runs, not a new failure.
- **Failed calls:**
  - q338 called `search`, which does not exist. The error suggested `models search-consents …` instead of
    `search all`.
  - q062 hit the 2-second search limit twice on `search all` with `limit` 20. That happened with 1 worker, on a
    machine that was also running other sessions.
- No stop rule fired:
  - no error and no scan flag, store bypass included;
  - at most 2 failed calls in a row;
  - no `tools_search` with no words.
- Price: $0.043 at list price and 1,161,481 tokens, on the subscription. The judge cost $0.012: it re-judged the 2
  pilot answers as well, with the same verdicts.

## The Bash pilot: q026 and q326

`run.py answer --name npm --setups wcat-bash --pilot --workers 1`, then `run.py gate --name npm --setups wcat-bash`
(passed).

| Question | Correct (votes) | Calls: before / after / npm | Saved to a file | Flags |
| --- | --- | --- | ---: | --- |
| q026 | yes (2 of 2) | 4 / 3 / 4 | 0 | none |
| q326 | yes (2 of 2) | 5 / 8 / 7 | 0 | none |

- The go list held:
  - both sessions ended cleanly on `claude-haiku-5-5`;
  - the init tool list was the same as before;
  - no store bypass: every call went through `wcat`, and no `sqlite3` was used;
  - the calls stayed within the limits (q026 ≤ 5, q326 ≤ 8).
- Price: $0.010 at list price and 277,954 tokens. The judge cost $0.003.
- Both sessions started with `wcat skill show`. Their first search was `wcat search "<words>"`, which fails with
  `unknown command '<words>'` and does not point to `search all`. That cost 1 call in q026 and 2 in q326. It is not
  new: it happened in 18 of 50 before sessions and 24 of 50 after sessions (same script, the transcripts of
  `runs/wcat-bash-*`).

## Bash against MCP on the 2 pilot questions

| | Correct | Calls q026, q326 | Saved to a file | Flags | List price |
| --- | ---: | --- | ---: | ---: | ---: |
| MCP (stage 1) | 2 / 2 | 5, 9 | 0 | 0 | $0.015 |
| Bash | 2 / 2 | 4, 7 | 0 | 0 | $0.010 |

Two questions that every round answered correctly. They show that both paths work, not which one answers better.

## Next stages and their price

From the mean measured session (MCP after2 $0.0186, Bash after $0.0075) and the same 6 questions in earlier rounds:

| Stage | Sessions | Tokens | List price | Judge |
| --- | ---: | ---: | ---: | ---: |
| Bash stage 2 (the same 6 questions) | 6 | about 1.4 to 1.6 million | about $0.05 | about $0.01 |
| MCP stage 3 (15 questions) | 15 | about 5.2 million | about $0.28 | about $0.04 |
| Bash stage 3 (15 questions) | 15 | about 3.6 million | about $0.11 | about $0.04 |

## Bash stage 2: the same 6 questions (2026-11-30, later the same day)

The owner approved it after the review above. `run.py answer --name npm --setups wcat-bash --workers 1 --ids <the 6>`,
then `run.py gate --name npm --setups wcat-bash` (passed) and `judge.py`
([judge-npm-bash-stage2.json](judge-npm-bash-stage2.json)).

| Question | Correct (votes) | Calls: before / after / npm | Saved to a file | Bare `wcat search` | Flags |
| --- | --- | --- | ---: | ---: | --- |
| q338 | yes (2 of 2) | 5 / 4 / 4 | 0 | 0 | none |
| q081 | yes (2 of 2) | 9 / 8 / 5 | 0 | 0 | none |
| q263 | yes (2 of 2) | 13 / 14 / 11 | 0 | 2 | none |
| q335 | yes (2 of 2) | 8 / 5 / 4 | 0 | 0 | none |
| q172 | yes (2 of 2) | 5 / 6 / 5 | 0 | 1 | none |
| q062 | yes (2 of 2) | 4 / 3 / 6 | 0 | 0 | none |

- 6 of 6 correct, median 5 calls (before 6.5, after 5.5). No store bypass, no scan flag, no error. The only wcat errors
  in the output are the 3 bare searches (`validation_error`).
- Price: $0.043 at list price and 1,119,361 tokens on the subscription. The judge cost $0.012, and it re-judged the 2
  pilot answers with the same verdicts.
- Sessions took 12 to 89 s, against 11 to 31 s for MCP stage 2: other sessions were loading the machine. Wall time is
  not compared here.

### Bash against MCP on the same 6

| | Correct | Median calls | Saved to a file | Store bypass | List price |
| --- | ---: | ---: | ---: | ---: | ---: |
| MCP (stage 2) | 5 / 6 | 9 | 0 | 0 | $0.043 |
| Bash (stage 2) | 6 / 6 | 5 | 0 | 0 | $0.043 |

The difference is q263, the question with no answer, which flipped between runs before. One run of 6 questions
cannot tell the two paths apart on correctness. Bash takes fewer calls, as in every earlier round.

### The bare `wcat search` comes before the skill is read

[first_search.py](first_search.py) over every Bash transcript of this page (`runs/wcat-bash-*`, 108 sessions):

- 46 sessions start their first search with a bare `wcat search "<words>"`: 18 before, 24 after, 4 npm.
- **In all 46, that call went out in the same turn as `wcat skill show`, before its result came back.** The agent
  guessed the command and did not read it in the skill. The skill's first line says "Start every question ... with
  `wcat search all`".
- So rewriting the skill would not stop the guess. Something in the CLI would: `wcat search <words>` could run
  `search all`, or the error could name `wcat search all`.
