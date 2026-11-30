# Review of stage 1: the MCP-only pilot on the npm packages

2026-11-30. Design: [design-npm-round.md](design-npm-round.md). The owner chose the MCP-only pilot (2 sessions) on his
Claude Code subscription, and approved the DeepSeek judge.

**Verdict: go for stage 2 over MCP. Bash has not run: it needs its own 2-session pilot before it joins a stage.**
Stage 2 does not start until the owner says so.

## The go list

| Line | Result |
| --- | --- |
| Sessions end cleanly, `init.model` is `claude-haiku-5-5` | pass: 2 of 2, no `is_error`, no harness problem |
| No scan flag: answer key, network, token, store bypass | pass: none in either session |
| The `wcat` server connected and was called | pass: `run.py gate --name npm --setups wcat-mcp` |
| Input parity: init tool list equal to before on the same question | pass: the same list in both sessions |
| 0 `wcat_tools_search` answers saved to a file | pass: 0 of 3 (and 0 of 9 tool answers in all) |
| Calls ≤ the after round: q026 ≤ 7, q326 ≤ 22 | pass: 5 and 9 |
| Every transcript read by hand | done, below |

## Numbers

| Question | Correct (votes) | Calls: before / after2 / npm | Biggest tool answer, chars | List price | Tokens: input / cache write / cache read / output |
| --- | --- | --- | ---: | ---: | --- |
| q026 | yes (2 of 2) | 10 / 7 / 5 | 9,852 | $0.0077 | 10 / 31,412 / 93,967 / 897 |
| q326 | yes (2 of 2) | 29 / 10 / 9 | 10,757 | $0.0074 | 14 / 22,563 / 183,234 / 2,026 |

- Median calls 7, against 19.5 before and 8.5 in after2 on the same two questions. Each count includes one Claude Code
  `ToolSearch` call that loads the wcat tools, as in every earlier round.
- Agent $0.0150 at list price (334,123 tokens), billed to nothing: the subscription. Judge $0.0026 at DeepSeek's list
  price ([judge-npm-pilot.json](judge-npm-pilot.json), 0 failed votes).

## The transcripts

- **q026** (the talk with the father in May): `ToolSearch`, one `wcat_tools_search` ("search messages notes
  calendar", 7,190 characters), `search all` and `search notes` side by side, then `show` on two notes. The answer
  names the date, the topic (cross-border REITs) and both risks, with the two sources.
- **q326** (the MBA division of labour): `ToolSearch`, two `wcat_tools_search` (5,719 and 2,281 characters), three
  `search all`, three `show` with several references each. The answer says the plan is a bad idea and cites the
  February conflict and the March defence.
- No refused command, no failed call, no empty result, no `tools_search` with no words, no `Read` call.
- The earlier rounds' main failure, a wrong argument name, did not occur: every `show` passed `ref`.

## What this pilot cannot say

Two questions that every earlier round answered correctly: the pilot checks the mechanics, not correctness. One run of
each.

## Next

- Stage 2 over MCP: 6 questions (the next 5 of batch 1 and q062), 6 sessions, about $0.11 at list price and about
  2.1 million tokens on the subscription, plus about $0.01 for the judge. It needs `run.py answer --ids`.
- The Bash pilot, if the owner wants the Bash row: 2 sessions, about $0.012 and about 372,000 tokens.
