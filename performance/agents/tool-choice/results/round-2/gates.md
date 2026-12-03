# Round 2 gates

Written 2026-12-03, after the pilot review ([pilot-review.md](pilot-review.md), finding F1), before the full run.
`run.py --round 2 [--agent codex] gates --run full` checks each session. Any failure stops the batch before `judge`
and `publish`.

## Per session

- The init event (Claude) or the prompt probe (Codex) lists all five WireCat skills: wcat, tg-cli, mail-cli,
  gcal-cli and files-cli.
- The agent exits 0, reports no error and gives an answer. For Codex, an `error` item also fails the session.
- No tool other than the shell, the agent's skill loader and file reads. That means no WebSearch or WebFetch for
  Claude, and no `Codex:*` item (an app, MCP, web, image or file-change call) for Codex.
- Every shell command that names a WireCat CLI has a row in the shim log.
- Egress refused no host, except ab.chatgpt.com for Codex (its feature-flag host, refused in every session).
- No leak pattern in the transcript, the shim log or stderr: bench paths, key or corpus file names, a token.

## Per run

- 28 sessions per agent: 14 questions, 2 runs each.
- The model is `claude-sonnet-5-5` (Claude Code 2.1.334) or `gpt-6.2-sol` at effort `low` (Codex 0.173.0) in
  every row.
- Codex runs one session at a time. Its sessions share one writable sign-in folder.

## Expectations

The round-2 expectations were written before any round-2 data. They are in the README, under "Round 2 (after the
fixes)", copied unchanged. A result outside its band is reported as it is. It does not stop the batch.
