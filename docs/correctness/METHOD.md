# Correctness audit: method

An audit that looks for a step a command should take and does not: a message received and never saved, a cursor moved
before the write, a log record or a lock that is missing. Such code runs, passes its tests and reads well, so a review
of the lines that are there does not find it. This page is the full list of checks and how to run them, so that a later
run checks the same things.

Why it exists: `max serve` acknowledged every message and saved none
([max-cli#1089](https://github.com/WireCatLabs/max-cli/issues/1089)). The adapter passed its contract suite, because
the server did not go through the adapter.

Results never go into this public repository. A run writes to `reports/correctness/<YYYY-MM-DD>/` in the private
`cli-private` repository. Security has its own audit: [`../security/METHOD.md`](../security/METHOD.md). A security
problem found here goes to its register.

## How a run goes

1. **Scope.** List the repositories and the commit of each default branch. A repository left out is named with the
   reason. Read code at that commit, never from a shared checkout.
2. **Inventory.** For each CLI, print the command tree (`<cli> commands --json`) and list what has no command: `serve`
   and other servers, MCP, timers, hooks, webhooks, engines in another language, exit and signal handlers. Every row of
   the inventory gets a verdict. A row nobody looked at is reported as such.
3. **Trace, one path at a time.** Follow the data from where it enters to where it ends, and write down each step. Then
   compare the steps with the checks below and with a sibling command that does the same job. A step the sibling has
   and this path lacks is a candidate.
4. **Compare with the promise.** Read the command's help, its docs page and the changelog. A promise the code does not
   keep is a finding, and so is a behaviour the docs deny.
5. **Try to disprove each candidate.** Look for the missing step in a wrapper, a base class, the runner or a caller. Look
   for a comment, a ruling or a test that says the omission is meant.
6. **Prove it.** Run the smallest test or script that shows the wrong result, on synthetic data and a temporary store.
   A candidate that was only read stays marked `read`.
7. **Fix at the root and close the class.** A fix comes with a test that fails without it, and with a guard that catches
   the next one of its kind: [below](#a-guard-for-each-class).
8. **Independent check.** Someone who did not find it reproduces every finding of severity high before it is fixed.

## Evidence

| Word | Means |
|---|---|
| `ran` | a test, a script or a command showed the wrong result, and the report says which |
| `read` | the code says so and nobody ran it |
| `unknown` | it depends on a service's behaviour that was not observed |

Severity: **high** loses or corrupts data, sends or deletes something not asked for, or reports success for a failure ·
**medium** a wrong or incomplete answer, a hang, a lost diagnostic, a retry that repeats work · **low** the rest. A
finding that is style or taste is not a finding here.

Each check ends as `ok` (with the line or test that shows it), `finding`, `n/a` (with the reason) or `not checked`.
"No findings" without the list of what was checked does not count as a result.

## Checks

The rule in brackets is the [WireCat standard](https://github.com/WireCatLabs/cli-base/blob/main/docs/standards/README.md)
the check enforces. A check with no rule rests on this page.

### A. Data arrives and is kept

- **A1** Every kind of item a path receives is saved, or the docs say it is not. Go through the event union, the webhook
  fields and the API's response types one kind at a time.
- **A2** The acknowledgement, cursor, offset, `handled` mark and success exit come after the save, never before it.
- **A3** A failed save is retried, or keeps the cursor where it was, or is reported. It never counts as done.
- **A4** What arrived before a stop, a restart, a compaction, a reconnect or an upgrade is saved before the process ends.
- **A5** The same item twice, an old copy after a newer one, and a deletion before its item each leave the right state.
- **A6** What arrived while nothing ran is fetched at the next start, or the docs say it is lost. A newer item does not
  hide the gap before it.
- **A7** A read that prints items also saves them where the CLI promises a local copy, for every variant: by date, by
  topic, by search, around an id, media, comments.
- **A8** A write that changed something at the service updates the local copy: send, edit, delete, forward, react, star,
  rename, move, archive.
- **A9** A partial copy (a search hit, a preview, an old page) does not overwrite a fuller or newer one.
- **A10** A row or field that cannot be read or mapped is counted and reported, not dropped.

### B. The store

- **B1** Data that belongs together is written in one transaction, with no `await` inside it (WC-STORE-6).
- **B2** Every read and write names its account, and none reaches another profile's rows (WC-STORE-3).
- **B3** A deletion clears the text everywhere it was copied: search index, vectors, revisions, transcripts, exports
  (WC-STORE-11).
- **B4** An index, counter or cache that depends on a row changes with it.
- **B5** A busy store, a full disk, a read-only file and a store of a newer version each give a named error and lose
  nothing (WC-STORE-10).
- **B6** A long write lets others in, and two processes on one store both finish.
- **B7** Values survive the round trip: large ids, `bigint`, `null` against missing, empty text, emoji, long text, time
  zones (WC-TIME-1). Test on every supported Node and on Bun, not only the version in CI.
- **B8** A CLI's own files (state, tokens, cursors) are written atomically and survive a kill in the middle.

### C. Syncs, pages and limits

- **C1** Every page is read. Check the last page, an empty page in the middle, a cursor that repeats and a page size the
  service lowers.
- **C2** A stop halfway keeps what was saved, and the next run goes on from there (WC-LIFE-12, WC-LIFE-13).
- **C3** Progress moves only past what was saved, and a failed item is retried later or named.
- **C4** An answer that is cut short says so: `page`, `meta`, `partial`, and the exit code (WC-OUT-5, WC-OUT-8).
- **C5** An item changed, moved or deleted at the service during the sync ends in the right state. A deletion is
  concluded only from a complete list.
- **C6** The request budget, the pause between requests and the service's rate-limit answer are respected (WC-LIFE-16).

### D. Writes to a service

- **D1** Every write passes the permission check, the send guard and the recipient list, on every way in: command, MCP,
  `serve`, reply rules, timers, `api` (WC-PERM-13).
- **D2** Every write attempt is in the send journal, also a refused one and one with an unknown outcome (WC-PERM-17).
- **D3** An unknown outcome is reported as such and never retried blindly (WC-LIFE-9, WC-PERM-16).
- **D4** `--dry-run` and previews change nothing, and show what the real run does.
- **D5** The answer comes from what the service confirmed, not from what was asked (WC-OUT-10).
- **D6** A batch reports each item, and one failure does not hide or undo the others.

### E. Locks and concurrency

- **E1** What must run once holds a lock: `serve`, a sync, a migration, a token refresh, an install.
- **E2** A lock is released on success, error, signal and crash, and a dead owner's lock is taken over.
- **E3** Two commands at once do not lose each other's change: read, change and write is one step, or is repeated on
  conflict.
- **E4** Events of one chat or record are handled in order, and nothing overtakes a save it depends on.
- **E5** No promise is left without a handler, and none is still running when the store or connection closes.

### F. Lifetime

- **F1** A one-shot command exits by itself on success, error, timeout and closed stdout (WC-LIFE-1, WC-LIFE-5).
- **F2** Ctrl-C and SIGTERM stop the work, keep what was done and give the shell's code (WC-LIFE-8).
- **F3** Sockets, timers, listeners, child processes and temporary files are closed or removed on every path.
- **F4** A long process survives a dropped network, sleep, an expired login and a changed setting, without growing in
  memory.
- **F5** Every request has a timeout, and only a read is repeated after a failure in transit (WC-LIFE-18).

### G. Logs, traces and events

- **G1** Every command that talks to a service runs inside cli-core's command run, so `runs` shows it with its requests,
  duration and outcome (WC-LIFE-15, WC-LIFE-17). Look for calls that bypass it: a raw `fetch`, a second client, a child
  process, a background task.
- **G2** Every long process records start, stop, reconnect, a skipped or failed item, and why it ended.
- **G3** A swallowed error leaves a trace. List each empty `catch`, `.catch(() => {})` and `void promise`, and give the
  reason it is safe.
- **G4** A repeated failure is visible after the first time, with a count, and does not flood the log.
- **G5** The run id or operation id links the log record, the send journal and the answer.
- **G6** No message text, token, phone number or address is in a log, an event, an error or a process argument
  (WC-TEST-8).

### H. Errors and answers

- **H1** Every failure has the right `code`, `reason` and exit code, on stderr, with stdout empty (WC-OUT-14, WC-OUT-18).
- **H2** Nothing prints success after a part failed. "Nothing found" and "could not look" are different answers.
- **H3** The human view, `--json`, `--jsonl` and MCP give the same facts (WC-OUT-2, WC-MCP-10).
- **H4** `retryable` is true only when repeating is safe (WC-OUT-20).
- **H5** A warning reaches the person in machine mode too, on stderr or in `meta`.

### I. Every way in behaves alike

- **I1** The same action through a command, MCP, the `serve` relay, a timer and `api` saves, logs, checks and reports the
  same way.
- **I2** `--offline` contacts nothing, and an online read falls back only when it says so.
- **I3** Options do what the help says in every combination that is allowed. An option that is ignored is a finding.
- **I4** A personal account and a bot, and each profile, follow the same rules where the docs promise it.

### J. Setup, sign-in, upgrade and removal

- **J1** Tokens refresh before they expire, one process at a time, and the new one is saved before the old one is dropped.
- **J2** A revoked login, a locked keyring and a missing scope each give a named error with the next step, and do not end
  a server for good.
- **J3** An upgrade from the previous version keeps config, state, logins, services and timers (WC-TEST-14).
- **J4** `account remove`, sign-out and uninstall remove what they say, and name what they leave.
- **J5** Background units start the right binary with the right environment after a reboot and an upgrade.

### K. Platforms and versions

- **K1** Every supported Node version, Bun, Linux, macOS and Windows: paths, file modes, sockets, signals, line endings.
- **K2** Each version of a service's API and of a payload in use is handled, and an unknown field or kind is survived and
  reported.

### L. The safety net

- **L1** The CLI runs every shared suite that fits it. A missing one has a written reason.
- **L2** A test drives the real entry point (`run()`, `serve`, the webhook receiver), not only the layer below it.
- **L3** A fake refuses what the real service refuses, and can fail, delay, repeat and reorder (WC-TEST-19).
- **L4** For each promise in the docs there is a test that breaks when the promise does. Remove the step and see it fail.
- **L5** A union, a capability list or a table of kinds is exhaustive at compile time, so a new member cannot be
  forgotten.
- **L6** Skipped tests, known-broken lists and exceptions are current, each with a reason.

## What finds a missing step

- **Search for the pair.** Each of these has a partner; list the first and look for the second: receive and save, lock and
  release, open and close, `on` and `off`, start and stop, write and journal, delete and purge, page and next page,
  set and clear a timer.
- **Compare siblings.** Put the same command of three CLIs side by side. The odd one out is wrong or undocumented.
- **Look for what goes around the shared code.** Shared wrappers save, log and guard. A path that calls the client
  directly gets none of it.
- **Break it on purpose.** Lock the store, close the socket, repeat the event, kill the process between two steps, return
  a 500 on page two.
- **Read the comments that ask people to remember.** "Add a line here too" is a check a compiler or a test should make.

## A guard for each class

A finding is one case. For each kind of gap, choose the first of these that can catch it, and add it with the fix:

1. **The type system**, when a list has to be complete: a `satisfies never` default, a `Record` over every member of a
   union, an argument that cannot be left out.
2. **A lint rule**, when the wrong code has a shape: a raw `fetch`, an empty `catch`, a store opened outside its module,
   a client called around its wrapper. Shared rules live in cli-base's Biome configuration, so every CLI gets them. A
   rule needs an example it reports and one it leaves alone, and an exception in the code says why.
3. **A shared suite in cli-core**, when only running it shows the gap: `serveEventCases` starts the CLI's real `serve`
   and reads the store. Break the code on purpose and see the suite fail.
4. **A CI check that the guard is used**, because a suite nobody runs guards nothing.

Do not add a guard that reports correct code often: people learn to ignore it. Write the reason when a class gets none.

## The report

`REPORT.md` of a run has the scope with commits, the inventory with a verdict for each row, a table of checks by CLI,
the findings, and what was not checked. A finding has: an id from the journal, severity, `ran` or `read`, repository and
`path:line` at the commit, the scenario from input to wrong result, what was tried to disprove it, the proposed root
fix, and the guard for its class. One cause in several CLIs is one finding.

A finding ends as fixed (with its pull request), accepted (with the owner's ruling) or in the backlog. Add a new kind of
gap to this list in the same pull request as its fix.

## Running it with agents

- One agent takes one CLI, or one check group across cli-core. Give it this page, the commit, its rows of the inventory
  and the known findings, so it does not report them again.
- Ask for the table of checks as well as the findings, and for what was not checked.
- Agents that read run side by side. Anything that builds or tests goes through one lock, because memory runs out first.
- Another agent reproduces high findings from the scenario alone, without the first agent's reasoning.
- Fixes start after the findings are merged into one list. Agents fixing at once must not share files.
