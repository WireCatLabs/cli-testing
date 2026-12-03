# linear-cli: a cold start by two fresh agents

## Why

An agent given only "the owner's Linear is reached with `linear`" did badly with linear-cli 0.8.4: it never found
the skill, guessed UUIDs, used raw `api` calls, read stale rows after its own writes, and trusted a `--dry-run` that
passed with a wrong id. The question: after the fixes in
[cli-core #3636](https://github.com/WireCatLabs/cli-core/pull/3636), can a small and a mid-size model answer five
everyday requests from a cold start? The answer decided whether the linear-cli release goes out with these changes.

## Setup

- 2026-12-03. linear-cli built from branch `feat/agent-ergonomics` over the cli-core branch above, Node 24, Linux.
- Linear is an in-memory fake answering GraphQL from synthetic rows ([rows.mjs](rows.mjs)), run by
  [linear.mjs](linear.mjs) with a memory keyring and moved state folders. No account, no network.
- Two fresh Claude Code subagents: Haiku 5.5 (small) and Sonnet 5.5 (mid). The prompt names the command, the
  profile and five requests; it does not mention the skill, a search procedure or any flag. Writes only as a dry run.
- Every command an agent ran is logged by the wrapper; the checks below read that log, not the agent's account.

The five requests: Cameron's open issues in project P-ENG-124 with due dates; ENG-525 with its comments; a dry run of
an issue assigned to Robin, priority High, due 2026-12-10, in milestone "🩹 Patch day (9–10 Dec)"; issues due on
4 Dec; the URL of the document "Node Upgrade Tracker (editable)".

## Results

| Check | Haiku 5.5 | Sonnet 5.5 |
|---|---|---|
| Read the skill within its first 3 commands | yes, 2nd | yes, 2nd |
| Raw `api` calls | 0 | 0 |
| UUIDs typed | 0 | 0 |
| Answers matching the data | 5 of 5 | 5 of 5 |
| Dry run passed with a bad id | no | no |
| Commands run | 10 | 8 |

Both dry runs answered `refused_by: ["issues.assign-others"]` with every reference resolved, and both agents said the
owner must allow the key rather than work around it.

## What it showed

- Names, handles, `P-ENG-124` and `due:` were enough: no agent needed an id.
- Both agents could name a comment's author only by id. Fixed in the same pull request (`author_name`).
- The small model ran two extra reads (`search`, `projects list`) to confirm what it already had.

## Not measured

- A live Linear workspace, real names with typos, or questions without a named project.
- More than one run per model, so the counts are not rates.
- Writes that really reach Linear.
