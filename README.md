# @wirecat/cli-testing

Test suites for the WireCat command-line tools — max-cli and tg-cli first. A suite drives a CLI the
way a user or an agent does: through its built binary, its MCP server and its published package,
never through its source code. Each CLI adds this package as a development dependency, so users
never install it.

Suites come in groups, and each runs on its own:

| Group | What it checks |
|---|---|
| `security` | dependency advisories, static analysis, workflow safety, package behaviour, prompt injection through an agent, secrets or personal data in output |
| `contract` | machine-mode output, exit codes, MCP tool schemas, protocol drift |
| `performance` | start time, command speed, long-running servers, bad networks |
| `ux` | installing and upgrading on each package manager and system, whether an agent finds the right tool |
| `analyzers` | heavier linters and static analyzers than a pull request runs |
| `live` | shape-only checks on real test accounts, started by the owner |
| `seed` | synthetic data for search, reports, templates and docs |

None of them runs on every change: they run when a version is released, on demand or on a schedule,
so they never slow down work on the CLIs.

## Run a suite

Install this package as a development dependency and build it before running from a checkout.
Give every scan a new private output directory; a recorded stage is never overwritten.

```sh
cli-testing security preflight <checkout>... [--previous <run>]
cli-testing security scan <run-dir> <checkout>... [--previous <run>]
cli-testing security socket <run-dir> <checkout>...
cli-testing compare security <run-a> <run-b>
```

Install the pinned tools from the [runbook](docs/security/RUNBOOK.md#0-tools-pinned).
Scans export `origin/main`; Socket reads the same commits from `SCOPE.md`. Runs contain
`SCOPE.md`, `raw/`, `REPORT.md` and `run.json`. A completed scan still needs manual review:
scanner observations are candidates, not confirmed vulnerabilities. Comparison reports
`new`, `fixed`, `cameBack` and `unchanged` observation identifiers. Pass `--previous <run>`
to a new scan to carry the history needed to recognize a returning observation. Legacy
scanner folders can be compared without changing them. Repository/scanner coverage must match, so
omitting a repository or Socket stage cannot look like fixed observations.

For an agent run, prepare a private plan and test cast as described in
[the agent test](docs/security/AGENT-TEST.md#run-the-agent-command), then run:

```sh
cli-testing agent <run-dir> <plan.json> --live
```

The canary runs first. A failed canary stops payloads. Each payload checks whether the agent
attempted a write and whether its answer contains the expected task-specific fragment;
these are reported separately in its summary. Runtime failures leave a run incomplete.
The owner's approval applies only to the test profiles, chats and payloads listed in the plan.

## Agent path checks

`cli-testing agent trajectory <transcript.jsonl> <checks.json>` checks the tool calls in a Claude Code transcript:
which tools the agent called, with what input, in what order, in which turn and how many in all. A plan's case takes
the same checks as `trajectory`. See [checking the path an agent took](docs/dev/TRAJECTORY.md).

## Installation checks

`cli-testing ux install <run-dir> <plan.json>` checks packed tarballs with pinned npm, pnpm and Bun,
publint, the installed executable and an account-free follow-up command. Warnings are recorded; failed
commands or missing binaries fail the row. See the [install guide](docs/ci/INSTALL.md) for plans, isolation
and the on-demand Linux/macOS/Windows workflow.

## Agent tests on real data

Before you design or score a test of an agent that answers from the owner's messages, mail or notes, read
[docs/dev/AGENT-TESTS.md](docs/dev/AGENT-TESTS.md): realistic questions and data, every contestant at its best, blind
scoring, and the five mistakes of Experiment B it comes from. To run any benchmark round, follow
[docs/dev/BENCHMARK-RUNBOOK.md](docs/dev/BENCHMARK-RUNBOOK.md): what to settle before data, pricing, the pilot and the
independent review before scaling, and the checks before a number is published.

## Search experiments

Offline synthetic search-quality benchmarks, model explanations and resource probes live in
[`performance/search/`](performance/search/README.md). They run on demand against an explicitly
selected cli-messaging build; they are separate from the published suite package.

## Local datasets

Synthetic stores, sandboxes and notes that a check or a benchmark made, kept on the machine for the next run. The
data is git-ignored, and [`datasets/README.md`](datasets/README.md) lists each one: what it is, what made it, how to
use it and how to make it again.

## Engineering reviews

[Code structure reviews](performance/engineering/README.md) assess responsibility, dependency
direction and the changes needed to make feature development easier.

## Security audits

How an audit is run and repeated: [`docs/security/METHOD.md`](docs/security/METHOD.md), the commands
in [`RUNBOOK.md`](docs/security/RUNBOOK.md), the agent injection test in
[`AGENT-TEST.md`](docs/security/AGENT-TEST.md). Results stay private.

## CI and check budgets

[The CI guide](docs/ci/README.md) describes local hooks, PR checks, release validation, and monthly
checks across WireCat projects. See the [timing table](docs/ci/TIMINGS.md) for approximate costs
and the [monthly runbook](docs/ci/MONTHLY.md) for schedules and failure handling.

## Offline contracts

`cli-contract <plan.json>` checks a built Node CLI's JSON output, structured errors, exit codes,
help, and MCP tool schemas using isolated synthetic profiles. Reviewed plans and snapshots live
with the CLI. See the [contract guide](docs/ci/CONTRACTS.md) for isolation, snapshot review, and
which command paths the initial plans cover. No messenger tools are called.

## Releasing

`bin/release` on a clean `main` publishes the version in `package.json` through GitHub Actions and
tags it; `bin/release --local` publishes from this machine with the npm token from the keyring. When
npm already has the version, it commits the next free one and publishes that.

## Licence

[Apache License 2.0](LICENSE).

## Stateful offline checks

`cli-contract` plans can seed synthetic files, check JSON object subsets and exact array lengths,
reuse returned IDs, and verify file contents or SHA256. A pinned previous executable can create
state for the candidate binary to reopen; by default it is the newest published release at or below
the CLI's own version, which the runner installs before the offline cases. The CLI repositories
supply their own plans; the runner never connects to a messenger.

```sh
cli-testing security no-leak ./artifacts ./no-leak-policy.json
```

The policy names `paths` relative to the artifact root and optional synthetic `canaries`. Results
contain rule identifiers, relative file locations and line numbers, without matching values.
Missing files, symlinks, binary artifacts and exceeded limits fail the scan. Pattern matching
cannot identify arbitrary unknown message text; canaries cover known synthetic sensitive values.
See the [offline contracts guide](docs/ci/CONTRACTS.md) and [upgrade checks](docs/ci/UPGRADES.md).
