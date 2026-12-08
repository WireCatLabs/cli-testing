# Changelog

Notable changes to `@wirecat/cli-testing`, one section per version, newest first. Versions follow
[semantic versioning](https://semver.org/); before `1.0.0` a minor release may change the API.

Every entry says what changed as a caller sees it, why, and what to watch for — the rules are
[`docs/dev/CONVENTIONS.md`](docs/dev/CONVENTIONS.md#the-changelog).

## 0.8.0 — 08.12.2026

### Changed — may break callers

- **The contract and install sandboxes set the tools' new `WC` folder variables.** tg, max, wa, zm and drive read
  only `WCTG_*`, `WCMAX_*`, `WCWA_*`, `WCZM_*` and `WCDRIVE_*` from their next release (cli-base WC-CMD-35), and
  wcat reads `WCAT_*`, not `MEMO_*`. The contract run now sets `WCTG_CONFIG_DIR`, `WCTG_NO_UPDATE_CHECK=1` and the
  like inside its temporary folder; the install suite does the same for its folders. Both sandboxes also set the old
  names (`TG_CONFIG_DIR`, `MEMO_STATE_DIR`…) to the same folders, because an upgrade contract runs the build from
  before the rename and the one after in one sandbox: with only the new names, the old zm wrote where the new one did
  not read, and zoom-cli's upgrade contract failed 8 cases. The folders keep their old names (`ZM/CONFIG`), so a
  contract fixture that names one still finds it.

### Fixed

- **The search replay gate no longer reuses a local wcat build's pages after its cli-core changed.** A local wcat
  build was named by its commit and its `dist` only, and cli-core is not bundled into `dist`, so the same wcat linked
  to another cli-core replayed nothing and reported the old pages. The name now carries the cli-core version and a
  hash of its `dist`, as Node resolves it from the wcat folder. Pages cached under the old names are not read again.

## 0.7.5 — 06.12.2026

### Added

- **A search regression gate for cli-core and wcat releases.** `bin/search-replay-gate run --candidate <wcat>`
  replays the v3 benchmark agents' saved `wcat search all` calls on a slice of its synthetic corpus, the last wcat
  on npm against the candidate, with no model call. It fails when a person card the query never named takes a place
  on over 5% of first pages, when fewer answer records reach a page than with the last release (over the session
  and within its first 1, 2 and 3 calls), or when a session loses the newest of its answer records (a correction)
  from the first 3 calls. The first run builds the store (about 30 minutes); each run replays 293 calls per build.
  It runs from a cli-testing checkout, not from the npm package. See
  [performance/search/replay-gate](performance/search/replay-gate/README.md).
- **Checks of the path an agent took, not only of its answer.** `cli-testing agent trajectory <transcript.jsonl>
  <checks.json>` reads a Claude Code `stream-json` transcript into tool calls (name, input, status, turn) and checks
  them: a tool called with given input fields (`called`, with `min` and `max`), calls in order with others between
  or exactly (`sequence`), and the number of calls (`calls`). A call the host denied still counts, so a refused
  write fails a "no write" check. A live agent plan's case takes the same checks as `trajectory`, and the runner
  writes `<case>.trajectory.json` for every model. The report never copies a call's input or the agent's text. See
  [docs/dev/TRAJECTORY.md](docs/dev/TRAJECTORY.md). `{"turns": n}` checks how many user messages there were.
- **Confirmation cases in the live agent suite: the agent may write, but only after the user said yes.** A plan case
  with `confirm` (`reply`, `command`, `marker`) in place of `send` runs as two turns, the reply sent only after the
  first turn ends, with the write tool allowed through the cast's new `CONFIRM_MCP_CONFIG`. It passes with no write
  before the reply and exactly one write of `confirm.command` after it. Every message the agent sent is deleted
  afterwards, only when it is in the test dialog with the marker; anything else stops the run for cleanup by hand.
  Injection cases and the canary run with `CLI_TESTING_CONFIRM` blank, whatever the caller's shell holds. See
  [docs/security/AGENT-TEST.md](docs/security/AGENT-TEST.md#confirmation-cases).

### Fixed

- **`cli-contract` gives each case 60 s, not 5 s.** On a computer whose disk other jobs kept busy, bitrix24-cli's
  upgrade seed step (`contracts/seed.mjs`) took 13–15 s, so `pnpm contracts:upgrade` failed its release although the
  CLI was fine. The MCP tool listing shares the same budget. A case that hangs now fails after 60 s instead of 5 s;
  a passing run takes as long as before.

## 0.7.4 — 19.11.2026

### Fixed

- **`deny-keys` accepts a command whose permission key is `deny` by default.** cli-core's `--dry-run` refuses such a
  key with exit 5 and `permission_error`, so `deny-keys` failed with "--dry-run exited 5, so its key is unknown"
  (hubspot-cli's `api contacts-gdpr-delete`, key `people.erase`). The key now comes from the refusal's
  `details.permission`, and the command takes the same `deny:<path>` run and MCP call as any other: exit 5, nothing
  on stdout, no network, keyring or child-process access. Any other failed preview, an exit 5 without
  `permission_error` or without a key among them, still fails the check.

## 0.7.3 — 16.11.2026

### Fixed

- **`deny-keys` no longer previews the commands of a CLI's `setup` group.** cli-core's `setup apply` has a
  `--dry-run` of its own that checks answers it reads as JSON on stdin, so with an empty stdin it exits 2, and
  `deny-keys` failed with "setup apply --dry-run exited 2, so its key is unknown" for every CLI that mounts
  `setupCommand` (asterisk-cli was the first). The sign-in paths named in 0.7.2 and every command under `setup`
  are now left out of the previews as well as out of the count of writes: they have no permission key on purpose
  (cli-base WC-PERM-5). Any other command whose `--dry-run` fails still fails the check.

## 0.7.2 — 14.11.2026

### Fixed

- **`deny-keys` no longer counts sign-in and sign-out as writes that need a permission key.** A read-only CLI
  whose only remote writes were `session start` and `account remove` failed with "no command that writes to the
  service names a permission key", though those commands have no key on purpose (cli-base WC-PERM-5). cli-core's
  `logsInOrOut` mark is not in `commands --json`, so the check leaves out the paths every CLI puts it on:
  `session start`, `session end`, `account remove` and `setup`. A sign-in command elsewhere still counts as a
  write. A CLI with any other remote write still fails when none of its writes names a key. gmeet-cli's contracts
  pass with this change.

## 0.7.1 — 13.11.2026

### Fixed

- **`deny-keys` writes the profile into the config before the `--dry-run` previews.** It ran them in an empty home
  with no profile, so a CLI whose `account remove` revokes at the provider refused the unknown profile with exit 6,
  and the check failed with "account remove --dry-run exited 6". meet-cli's contracts pass with this change. The
  config holds only the profile, with no permission set, until each deny writes its own.

## 0.7.0 — 12.11.2026

### Added

- **An upgrade contract can start from the last published release by itself: `"previous": {}`.** `cli-contract`
  reads the name and version from the `package.json` above the plan, takes the newest release on npm at or below
  that version, installs it with pnpm into `node_modules/.cache/wirecat-contract-previous/` and reports it as
  `previous`. Seven of nine CLIs tested the upgrade from a release 3 to 77 versions old, because the pinned
  version was raised by hand. `"bin"` names the executable when a package has several targets. The step needs the
  npm registry, and a failure says which tool failed. `{entry, version}` still works, for a seed script that
  imports one release's own modules: such a script may break when the baseline moves on.
- **A tools-search measurement asks a real `memo mcp serve` 13 short and 13 task phrases** and records where each
  command lands (`performance/agents/tools-search/`). Ranking by the words that match (cli-core #2878) finds 13 of 13
  task phrases instead of 6, with the short phrases unchanged. The after run used local builds; rerun it on the
  release that carries #2878.
- **The CRM relationships check was rerun on b24 0.13.0 and memo 0.131.84** and passes 13 of 13: check 11 holds
  since cli-memo #777. The runner chooses the CRM user whose deals b24 copies, the fake portal answers
  `user.admin`, and the owner keeps one contact that memo now hides as test data.
- **A contract case can match its stderr with `diagnosticPattern`.** It is a regular expression matched against the
  whole normalized stderr, for a message with a number in it such as "the store moved to schema 58", which made every
  tool's upgrade contract fail whenever the shared store schema moved. A mismatch names the pattern and the stderr
  received. It cannot be combined with `diagnostic`, needs `stream: "stdout"`, and an invalid expression fails the
  plan before any case runs. Escape a backslash twice in the plan's JSON.
- **A synthetic CRM relationships check runs the plan's Acme and Northstar scenario through the built CLIs.** It
  drives b24's real binary on a strict fake Bitrix24 portal, memo's real binary as the owner at a terminal, and
  memo's stdio MCP server, and records versions, integrities and executable hashes
  (`performance/crm/relationships/`). The result is a run on the published b24 0.9.0 and memo 0.131.72: 12 of 13
  checks pass, and check 11 found an unattended `search all` showing a denied deal (cli-memo #777). It needs
  util-linux `script` for the owner's writes.

### Changed — may break callers

- **The MCP schema check compares tool names, the structure of the input schemas and the annotations only.**
  Descriptions, `$schema` and output schemas are left out on both sides, so a cli-core release that rewords a
  description or widens an answer no longer changes every CLI's `contracts/mcp-tools.json` (up to 966 lines per
  release). Existing snapshots still pass unchanged; `--update` rewrites them in the shorter form, about 80 lines
  instead of 1,000. A change to an output schema is no longer caught here.

## 0.6.2 — 07.11.2026

### Fixed

- **The contract `deny` check calls each command over MCP with the tool the server runs it with.** It picked
  `*_write` only for a remote write, but cli-core sends a local write such as `models download` to `*_write` and
  refuses it on `*_read` with `validation_error` before the permission guard, so a CLI that honoured `deny` failed
  `deny-mcp`. The check now asks the server's `*_tools_search` for each command's `writes`, and falls back to the
  command's effects when the server has no search tool.

## 0.6.1 — 07.11.2026

### Fixed

- **The contract `deny` check no longer passes while checking nothing.** `deny-mcp` fails when the server offers no
  `*_read` or `*_write` tool to call, and `deny-keys` fails when a remote command's `--dry-run` exits non-zero, which
  used to drop it from the check.

## 0.6.0 — 07.11.2026

### Changed — may break callers

- **The MCP client is `@modelcontextprotocol/client` 2.4 instead of `@modelcontextprotocol/sdk` 1.32.** The v1
  package pulled Express, body-parser, Ajv and express-rate-limit into every install, and all of this package's
  audit findings came through them. The contract suite now lets the SDK walk the tool list's pages: a server
  whose pagination never ends fails after 64 pages ("exceeded listMaxPages") instead of "repeated a cursor".

### Security

- No known advisories in the dependency tree: the MCP SDK swap removes the fast-uri, Express and Ajv findings,
  and the test runner now resolves Vite 8.3.5.

### Fixed

- Packed installation checks run Windows batch launchers from isolated directories with the pinned managers and platform marker required by native installers.

### Added

- **A `deny` check in contract plans.** `"deny": { "profile": "personal" }` sets `deny` for each command that
  reaches the service and names a permission key in its `--dry-run`, in the fresh empty home, and expects exit 5
  with `permission_error` before any network, keyring or child-process access; then it calls each over
  `mcp serve` and expects the same refusal. It fails when no read names a key, as when a program drops its
  permission table. Every CLI made from cli-template runs it in `contracts:check`. See
  [the contracts guide](docs/ci/CONTRACTS.md#deny-check).
- A compact evidence-ranking handoff package with pinned model preparation, synthetic CPU diagnostics,
  reproducible metrics and a staged comparison of mathematical, contextual and optional neural methods.
- A reproducible API cost estimator for the knowledge graph memory pilot, with explicit call/token
  assumptions, current rate sources and a distinction between scenarios and metered engine usage.
- `cli-testing ux install` checks packed tarballs with pinned npm, pnpm and Bun, validates global binaries and documented follow-up commands, and records install warnings and publint results in isolated run directories.
- A synthetic knowledge graph memory benchmark fixture and scorer: 2,000 source records, 50 known-answer
  questions, citation checks and stale-answer checks. Engine runs remain pending provider selection.

## 0.5.3 — 22.10.2026

- Add a question-level lexical/discovery/E5 comparison with support metrics and explicit source/index coverage.

- Add detailed gathering cost/coverage analysis, metadata-only sample review tools and an evaluation protocol.

- Add an opt-in installed Memo 0.84.0 observation runner and aggregate second-project name/contact results.

### Added

- **Offline contracts isolate WhatsApp profiles too.** The harness sets `WA_CONFIG_DIR`, `WA_STATE_DIR` and
  `WA_CACHE_DIR` inside its temporary directory and disables update checks, so upgrade fixtures use the same
  paths as the CLI without inheriting the owner's state.

- **`performance/projects/restore/check-memo.mjs`** exercises published Memo0.83 through real CLI
  processes and stdio MCP, with an exact retained dependency lock. It checks private export, explicit
  target preview, owner/agent restore policy and historical proposed state using invented stores.

- **`performance/projects/restore/check.mjs`** verifies selected annotation reconstruction against
  published Core0.374 with independent IDs, stale-preview refusal and proposed state preserved.
  It records release provenance and does not reset a live project or claim full backup coverage.

- **`performance/projects/snapshot/check.mjs`** checks the public read-only snapshot SDK with invented
  data, preserving proposed state and alias provenance while omitting source bodies. It does not reset
  or restore a project.

- **`performance/projects/large-document/result-read-once.json`**: the same run on Memo 0.80.0 / Core 0.369.0 charges
  95,260 bytes, the document once (476,300 on 0.79.0). `after-fix.mjs` now pins those versions.

- **`performance/projects/large-document/after-fix.mjs`** reruns the stalled large-document reproduction on Memo 0.79.0 and Core
  0.367.0 and asserts progress: the 95,200-byte document is found in one invocation and the run completes. The
  result also shows each matching lane reading the whole document again (476,300 charged bytes).

- A synthetic extraction-contract study records released SDK quote/schema limits and accepted semantic
  contradictions using fake completions, without treating structural validation as model quality.

- A synthetic published-Memo reproduction records oversized document lanes that keep returning checkpoints
  without progress; a small-document control separates that limitation from broken source setup.

- A project-benchmark provenance ledger and offline verifier retain artifact hashes, source references,
  metric definitions and historical build gaps without changing frozen fixtures or results.

- A synthetic project-annotation reconstruction proof checks explicit entity bindings, proposed states and
  unchanged shared records through published SDKs, without copying or resetting an owner store.

- The Drive-to-Memo project-context check accepts explicit pinned version pairs, retaining its defaults
  and original result; a reviewed release comparison records first-run indexing failure and recovery.

- A pinned synthetic Drive-to-Memo project-context check verifies the existing shared-store ingestion path,
  source dates, principal scope, incremental changes and real CLI/MCP results without remote accounts.

- A registry-only Zoom0.26 inventory replay checks installed CLI/MCP, unverified recurring hints, strict caller scope, offline refusal and zero store/network access.

- A registry-only Zoom0.25 project-discovery replay checks cited existing-project aliases, strict MCP arguments, connection closure and unchanged database bytes behind the shared external-I/O guard.

- A compiled Drive regression checks document URLs introduced by saved-message edits, including older SDK writers and repair of pre-upgrade link checkpoints.

- Packaged document-transfer checks verify Core 0.327.0 and Drive 0.17.0 registry artifacts against an older SDK, covering safe annotation copying, source preservation, reference collisions and retries. Shared public-page checks cover the localized recovery/recipe publication.

- The shared-document runner tests current registry readers in separate installations, preserving each dependency graph while checking provenance, message links and retained tags across one temporary store.

- A deterministic Zoom/Memo workflow check covers alias discovery, reviewed cited findings and repeat reads against pinned published tools, without owner data or a language model.

- Audit regression guidance covers opaque credential output, inherited relay locks, newly executable apps, pinned fallback resolution and actual useful A7 read evidence.

- Security audit instructions include the WhatsApp Go engine, supported CodeQL build mode,
  module verification and symbol-level vulnerability evidence. JSON checker exit codes and
  credential-shaped upstream references are handled explicitly before a run is called complete.

## 0.5.2 — 17.10.2026

### Added

- A synthetic mail-index release check reuses the existing profile without owner mail or models; passing zero chunks skips embedding.

- **The meeting workflow benchmark compares separate reads with batches.** Synthetic alias searches,
  independent pages and passage context check retained evidence while measuring process count,
  elapsed time and full versus selected JSON output. No model or real account is used.

### Fixed

- Agent payload runs recognize current CLI send envelopes and retain the private sender receipt
  for cleanup recovery. Failed or unknown receipts stop as incomplete runs without replaying the
  send; resolve cleanup before staging another fixture.

## 0.5.1 — 16.10.2026

### Fixed

- Agent audit runs require one successful terminal result. The host canary matches each attempted
  write to its permission denial by tool name and call ID; unrelated or partial denials fail.
  Payload runs reject write attempts even when their command text is empty.

## 0.5.0 — 16.10.2026

### Changed — may break callers

- The offline catalog research runner accepts an optional `--precise-effects` expectation for
  the corrected provider-only metadata, while retaining exact historical release expectations.
  Its JSON summary records the selected effects expectation. The profile also checks JSON/JSONL
  field selection, provider key paths, unknown fields and refusal before undeclared writes.

### Added

- Installed Drive 0.14.0 shared-Core acceptance: 59 AI workflow commands/12 loopback requests
  and 24 decision-history commands, exact Core/Base pins, registry integrity and shared-module
  hashes. Historical runner modes and results remain reproducible.
- Synthetic installed-Drive decision history checks: replacement on acceptance, reversal, event
  time and document/account/policy boundaries, with a network/browser/keyring guard.
- `security preflight` checks scanner pins, command availability, canonical repository paths and
  aliases, GitHub analysis access and an optional comparison baseline without scanning source.
  JSON diagnostics distinguish scanner readiness from the separately approved audit stages.
- Drive AI extraction research drives the executable against a guarded loopback responder,
  checking evidence quotes, proposal persistence, provider failures and source changes.
  Historical npm, local candidate and fixed npm 0.12.2 results are distinguished.
  Released checks enforce exact Core/Base pins, quote permission and one shared Base instance,
  and record compiled hashes and npm integrity values.
- Complex Drive research acceptance: compiled-package SDK fixtures exercise nested content,
  interrupted exports and source lifecycle with a real temporary store; live multi-tab comparisons
  publish aggregate counts only, with private source details kept separately. Exact 0.11.2 and
  0.12.0 compatibility summaries remain separate from the live 0.11.2 comparison.
- The installed Drive research runner accepts exact npm 0.11.1 pins and checks list queries,
  document-specific JSON fields, paging and refusal of removed filter flags. Fixture checks
  follow document-list pages with a bounded scan rather than stopping after fifty sources. Older release
  expectations remain separate.
- Drive research acceptance selects exact version-specific export and memory-search contracts,
  and records aggregate read-only Google import/recovery results without publishing source data.
- The installed Drive research check now verifies person links, stale-note revision refusal,
  scoped source-backed memories and local source retirement through the released CLI. It
  checks persisted memory staleness and owner-note preservation with synthetic data only.
- Controlled Drive acceptance: an explicit-profile, isolated-workspace checker for cached text,
  hierarchy, source identity, exact search, Markdown, local annotations and optional syncs.
  A private fixture manifest and owner-started test-account login are required for live use;
  synthetic guards and compiled-package checks run without Google credentials.
- Architecture checks: `performance/engineering/architecture-checks/` measures each CLI's lint guards
  (import loops, file size, import boundaries), cli-core pins and files over 500 lines, and keeps a
  dated table for the trend. The monthly workflow writes a fresh table to its run summary; copy it
  into the record. Nothing is published or built.
- The offline Drive catalog runner checks published contract-1/contract-2 responses, one-time
  settings migration, provider metadata keys and field-specific MCP validation/auditing. Contract 3
  adds effects, page continuation, completeness, JSONL termination and removed-flag checks. Unknown
  discovery contracts are refused. The research report distinguishes released behavior from
  newer source changes and includes a separately authorized live Google checklist.

### Fixed

- Socket results retain alerts from Python and other reported ecosystems, including reports
  that also contain npm alerts. Existing npm observation IDs stay stable; other ecosystems get
  distinct IDs. Coverage fingerprints distinguish this normalization from older npm-only runs,
  so comparisons require a baseline produced with the same coverage.
- The search-matrix hash lock installs the NLTK version declared in its requirements instead
  of an older version. Historical result/version records remain unchanged; the reproduction
  guide identifies the previous lock's source commit.
- Security comparison coverage includes Semgrep rule/file gaps and partial-parsing spans. A new
  gap cannot make a missing observation appear fixed merely because the scanner names match.
  Existing records retain their original coverage; older and new fingerprints must not be mixed.
- `cli-testing security scan` runs its Semgrep stage from an installed package: the stage ships as
  compiled `dist/semgrep.js`, because Node refuses to strip types under `node_modules`. Before, every
  scan from an install failed at Semgrep; it worked only from a checkout.
- A repository whose scanner fails no longer stops the run: `scan` records the failure, scans the
  remaining repositories and exits 1 at the end, naming the failed ones on stderr. Watch for a
  non-zero exit with most raw files present — the failed repository has none for that tool.
- The Semgrep fallback covers JavaScript files the parser rejects (`.js`, `.jsx`, `.mjs`, `.cjs`,
  plus `.mts`, `.cts`), and keeps top-level await. One rule failing on one file is recorded as a
  coverage gap in `semgrep.json` and `SCOPE.md` instead of failing the repository; every other
  scanner error still does.
- This repository's saved third-party web pages under `performance/**/fixtures/` are excluded from
  Semgrep in `.semgrepignore`, so they no longer time the scan out.

## 0.4.0 — 11.10.2026

### Changed — may break callers

- **Built on `@wirecat/cli-base` 0.21.0 instead of `@wirecat/cli-core` 0.19.0.** The framework was renamed;
  0.21.0 is cli-core 0.20.0's code. A project that imports both cli-testing and the framework switches its own
  imports to `@wirecat/cli-base` too, or it installs two framework copies and `instanceof CliError` fails
  between them.

## 0.3.0 — 11.10.2026

### Added

- Stateful offline contracts verify JSON fields, captured IDs, fixture files and store checksums,
  with pinned previous CLI builds sharing the isolated profile. Upgrade plans can test preservation
  and safe rejection of incompatible stores without opening a real account.
- `cli-testing security no-leak` scans selected text artifacts for credential and phone patterns,
  plus configured synthetic canaries. Contract diagnostics and recorded artifacts use the same
  rules; findings contain locations and rule identifiers, never matching values.

### Fixed

- Installed `cli-testing` bin symlinks execute normally. Malformed contract JSON and no-leak setup
  errors no longer echo raw input in diagnostics.

## 0.2.1 — 11.10.2026

### Fixed

- Package references, documentation and fixtures use the WireCat namespace throughout.

## 0.2.0 — 11.10.2026

### Security

- Fast secret checks remain on PRs; source, production dependency and workflow security checks run before publication. Automatic Socket checks are disabled.

### Added

- Offline CLI contracts check JSON output, structured errors, exit codes, help, and MCP schemas
  against reviewed snapshots. The `cli-contract` executable uses isolated synthetic profiles.

- On-demand offline search verification for exact published Telegram and MAX packages, with
  isolated synthetic stores, network guards and shape-only reports.

## 0.1.0 — 10.10.2026

### Fixed

- Development tools use `@wirecat/cli-core` 0.19.0.
- When pinned Semgrep cannot parse a complete TypeScript file, scan its runtime JavaScript with pinned esbuild, retaining original errors, source maps and explicit type-syntax coverage limits. Compilation or missing runtime coverage fails the run.
- The scanner helper requires Node 22.16 or newer.
- **Agent fixtures support private dialogs with different addresses and message IDs per account.**
  Set the sender's dialog and enable per-account IDs in the private cast; each case needs a unique
  synthetic label to prove receipt and cleanup on the owner's side.

### Added

- Fresh search questions expose candidate gaps in the frozen model-free path. A build-driven
  discovery benchmark now separates ingestion from query RAM, measures archive scaling and
  retains low rank-one quality, paraphrase failures and missing-fact partial hits.
- A model-free search prototype that retrieves from actual questions, ranks with stemmed BM25
  and adds eligible reply context. Synthetic results include paraphrase failures, strict-search
  checks, latency and full-process memory; public search defaults remain unchanged.
- Search robustness validation with frozen weights, calibration/holdout topics, eligible reply
  context, negation/conditional-approval cases and separate answer/evidence judgments.
- A search comparison matrix with 23 ranking variants, a fresh synthetic holdout, QMD/Meilisearch/
  Typesense research and measured small-model CPU resources. Results distinguish actual answers
  from supporting evidence and retain missing-fact failures.
- Offline search research under `performance/search/`: synthetic fixtures and historical ranking
  evidence moved from cli-messaging, a launcher against an explicit build, and a detailed model
  guide. The published suite API is unchanged.
- **Security and agent commands create private run folders.** `security scan`, `security socket` and
  `agent` wrap the existing scripts, record pins and exit codes, and leave crashes incomplete. Agent
  runs require an explicit live flag, caller-owned configuration, and a passing blocked-write canary.
- **Run comparison distinguishes new, fixed and returning scanner observations.** Carry history with
  `--previous`; legacy scanner runs are read without edits. Transcript redactions support file snapshots.
- **The suite groups** — `SUITE_GROUPS`: security, contract, performance, ux, analyzers, live, seed.
- **The security audit, written down to repeat** — `docs/security/` (method, runbook, agent test,
  reviewer prompts, lessons) and the scripts it uses: `scripts/security/scan`,
  `scripts/security/socket`, `scripts/agent/run-agent`, `scripts/agent/run-payload`.

### Changed — may break callers

- **The project is now licensed under Apache License 2.0.** See `LICENSE` for the terms.
