# Usability study: gthb vs other GitHub tools (2026-12-03)

Repository under test: **tj/commander.js** (public; long history, few open issues). Read only, everywhere.

## The questions (ask them as a user would; same wording for every tool)

1. what bugs are open in commander right now?
2. find the issue where people talk about async action handlers / promises
3. what happened in commander.js in the last 2 weeks? (issues and PRs opened, closed, merged)
4. who reviewed the most recent merged PR and what did they say?
5. which recent PRs changed lib/command.js?
6. what's in the latest release?
7. show me the newest closed issue with its discussion, summarise it in 3 lines
8. which open issues or PRs have nobody assigned?
9. what is the repo about and what's its default branch?
10. is there a PR that fixed the newest closed bug?
11. are there milestones? what is still open in them?
12. what did shadowspawn commit in the last month?
13. find everything (issues, PRs, commits) that mentions "help" and "subcommand"
14. how many issues were closed as not planned this year?

## What to record for every question and every command

Write one row per command to `<tool>-log.csv` in this folder (header:
`question,tool,command,exit,seconds,bytes_out,result,notes`), flushed after each row:

- `command`: exactly what you ran (no tokens; never print or paste a secret).
- `exit`, `seconds` (wall time; use `/usr/bin/time -f %e` or `date +%s.%N` around it), `bytes_out` (stdout bytes; tokens
  ~ bytes/4).
- `result`: `ok`, `wrong-data`, `not-found-data`, `invalid-command`, `unknown-command`, `invalid-flag`, `error`,
  `too-big`, `slow`.
- `notes`: what surprised you, what you expected instead.

Then per question in `<tool>-answers.md`: the answer, correct or not (verify against `gh` or the GitHub web API when
unsure), number of commands until a correct answer, failed attempts, total bytes read, total seconds, and what would
have made it one command.

## Rules

- Read only. Never create, edit, comment, label, star or react on GitHub. Never print a token.
- Do not read the tool's source code to find commands: use only what a user has (its `--help`, its docs, its skill,
  its error messages). That is the point: we measure what a normal user or agent hits.
- Write files only with the Write tool or by appending with `>>` to your own CSV; never `sed -i`, never a heredoc
  rewrite of a file, never `rm -rf`.
