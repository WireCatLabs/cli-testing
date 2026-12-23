# cli-testing — working rules

Test suites for the WireCat CLIs, published as `@wirecat/cli-testing` and used by tg-cli, max-cli, drive-cli,
zoom-cli and whatsapp-cli as a development dependency. Start with the one page that covers what you are about
to touch:

- [`docs/dev/ARCHITECTURE.md`](docs/dev/ARCHITECTURE.md) — the suite groups and how a CLI plugs in.
- [`docs/dev/BACKLOG.md`](docs/dev/BACKLOG.md) — what comes next, in order.
- [`docs/security/`](docs/security/METHOD.md) — how a security audit of every WireCat repository is
  run and repeated; its scripts are in `scripts/security/` and `scripts/agent/`. Vulnerabilities are
  reported as the [security policy](https://github.com/WireCatLabs/.github/blob/main/SECURITY.md) says.
- [`docs/correctness/METHOD.md`](docs/correctness/METHOD.md) — the checklist for finding a step a command should take and
  does not: saving, locks, logs, cursors. How to run and repeat it.
- [`docs/dev/CONVENTIONS.md`](docs/dev/CONVENTIONS.md) — the shared conventions, and what differs here.
- [`docs/dev/TESTING.md`](docs/dev/TESTING.md) — the checks and the coverage floor.
- [`docs/dev/agents.md`](docs/dev/agents.md) — what an agent may change here, and what stops it.

## The constraints that shape everything

1. **A suite drives a CLI from the outside.** Its binary, its MCP server, its published package —
   never its source. What a CLI must supply (its MCP command, how the test account sends and
   deletes, which chats are test chats) is config in that CLI's repository. `biome.json` refuses
   messenger libraries and cli-core under `src/`.
2. **Nothing touches a real account on its own.** `live` and the agent suite run only when the owner
   starts them, on the test profiles and test chats of a private cast that is never committed.
3. **Public tools, private results.** Run results, the findings register and the cast live in the
   private `cli-private` repository. Nothing here names an unfixed vulnerability.
4. **Speed of development comes first.** No suite runs on a pull request or a local commit: on a
   release, on demand or on a schedule only. This repository's own tests run once on each merge to
   `main`.
5. **No message, token or phone number in a fixture, an output file or a document.** Seed data is
   synthetic.
6. **Every external tool is pinned** — a version, and a checksum where it is a downloaded binary —
   and each run records the versions it used.

## Where results live

Every measurement of a WireCat CLI — benchmarks, comparisons, quality runs — lives here, under
`performance/<area>/<topic>/` with the script that produced it, even when the code measured is in another
repository. Its README opens with **why it was run** (what someone hit, the question, the decision it fed), then
setup with the exact command, results, what it showed, and what was not measured. Link it from the area's
README, and from `PROCESS.md` where the area keeps one. A run on the owner's real data publishes totals only;
queries, names and per-item rows go to `cli-private` (rule 3).

A test of an agent on the owner's real data follows [docs/dev/AGENT-TESTS.md](docs/dev/AGENT-TESTS.md) (rules from
Experiment B: realistic questions and data, every contestant at its best, blind scoring). Every benchmark round, on
real or synthetic data, follows [docs/dev/BENCHMARK-RUNBOOK.md](docs/dev/BENCHMARK-RUNBOOK.md): real rivals only, a
frozen judge, cost per stage told to the owner first, a pilot and an independent review before scaling.

## Local datasets

Synthetic data a check made and someone may reuse goes to `datasets/<name>/` in the main checkout, not to a
scratchpad, and gets a row in [`datasets/README.md`](datasets/README.md). The data is git-ignored. Never put the
owner's real data there (rule 5): no copy of `~/.local/share/WireCat/wirecat.db` or of a tool's real store.

## Comments

Sparse, and only *why*. No comment restating the line, no banners, no narrating the change.

## Deletions

Never delete or clean up mid-task. Append a line to `CLEANUP.md` (git-ignored, local only) — the path, why, the
date — and do the removals in one batch after the owner confirms. Never kill a process by name —
find the PID, confirm it is yours, kill that PID.

## Committing

Conventional commits. The pre-commit hook checks staged lint and secrets; no other local checks are required by default.

A branch off `main`, in a worktree, and a pull request. A change a caller can see gets a line under
`## Unreleased` in [`CHANGELOG.md`](CHANGELOG.md). `bin/release` on `main` publishes —
[README](README.md#releasing).

## Development check budget

Local commits check only staged lint and secrets. There is no pre-push check.
Config integrity, repository lint, Markdown, and secret detection run in PR CI.
The bounded `ci:quick` step adds typechecking for CLI packages or synthetic unit tests for the docs site.
Full tests, coverage and builds also run once on each merge to `main` (Linux only, no publishing).
Browser and platform suites run for releases, explicit manual validation, and monthly nonpublishing
validation. See the
[shared policy](https://github.com/WireCatLabs/community/blob/main/standards/README.md#ci-and-hooks).
